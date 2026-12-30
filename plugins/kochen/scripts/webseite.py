#!/usr/bin/env python3
"""Holt ein Rezept von einer Webseite.

    <python> webseite.py holen --adresse https://… --nach ORDNER
    <python> webseite.py uebernehmen --von ORDNER --kennung re-010003 --bilder 1 3

`holen` ruft die Seite ab und legt sie mit ihrem Text und ihren Bildern in
ORDNER, einen Zwischenordner außerhalb der Rezeptsammlung. Es nennt die
strukturierten Rezeptdaten der Seite (schema.org) und schreibt nichts in die
Rezeptsammlung.

`uebernehmen` legt nach der Freigabe die Sicherungskopie und die gewählten
Bilder unter der Kennung des Rezepts in die Rezeptsammlung und gibt die Felder
`adresse`, `sicherung` und `bilder` für sein Frontmatter aus. Das Rezept selbst
schreibt es nicht.

Rückgabe: 0 wenn es geklappt hat, 1 wenn die Adresse schon erfasst ist, 2 wenn
es nicht ging. Bei 1 und 2 steht der Grund auf stderr, und in der
Rezeptsammlung hat sich nichts geändert.
"""

from __future__ import annotations

import argparse
import codecs
import gzip
import http.client
import json
import re
import shutil
import sys
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from adressen import (  # noqa: E402
    ADRESSE, als_uri, eigene_adresse, vergleichbar, webseite_von,
)
from kochdaten import (  # noqa: E402
    REZEPT_PREFIX, Abbruch, finde_sammlung, konsole_vorbereiten,
    zerlege_kennung,
)
from pruefen import marker_zum_schreiben, verlange_erfasser  # noqa: E402
from rezeptseite import MINDESTBREITE, Bild, Rezeptdaten, Seite, lies_rezeptdaten, lies_seite  # noqa: E402

SEITE = "seite.html"
SEITENTEXT = "seite.txt"
SEITENANGABEN = "seite.json"

ZEITGRENZE = 20
SEITE_HOECHSTENS = 20_000_000
BILD_HOECHSTENS = 40_000_000
BILDER_HOECHSTENS = 60

KOPF = {"User-Agent": "Mozilla/5.0 (compatible; kochen-rezeptimport)"}


class SchonErfasst(Abbruch):
    """Die Adresse gehört zu einem Rezept, das es schon gibt."""


# --------------------------------------------------------------------------
# Was die Rezeptsammlung schon hat
# --------------------------------------------------------------------------

def feld_im_text(text: str, feld: str) -> str:
    """Ein Feld aus dem rohen Text, damit auch eine Datei mit einem Verstoß an
    anderer Stelle zählt."""
    m = re.search(rf"(?m)^{feld}:[ \t]*(\".*?\"|'.*?'|.+?)(?:\s+#.*)?\s*$", text)
    return m.group(1).strip("\"'") if m else ""


def brich_ab_wenn_erfasst(wurzel: Path, *adressen: str) -> None:
    gesucht = {vergleichbar(a) for a in adressen} - {None}
    for pfad in sorted((wurzel / "rezepte").glob("*.md")):
        text = pfad.read_text(encoding="utf-8", errors="replace")
        if vergleichbar(feld_im_text(text, "adresse")) in gesucht:
            raise SchonErfasst(
                f"Diese Adresse ist schon erfasst: {feld_im_text(text, 'kennung')} "
                f"„{feld_im_text(text, 'titel')}“, {pfad.relative_to(wurzel).as_posix()}")


def quelle_zu(wurzel: Path, adresse: str) -> str | None:
    """Kennung und Datei der Quelle, die diese Webseite schon führt."""
    for pfad in sorted((wurzel / "quellen").glob("*.md")):
        text = pfad.read_text(encoding="utf-8", errors="replace")
        if (feld_im_text(text, "art") == "webseite"
                and webseite_von(feld_im_text(text, "adresse")) == webseite_von(adresse)):
            return f"{feld_im_text(text, 'kennung')}, {pfad.relative_to(wurzel).as_posix()}"
    return None


# --------------------------------------------------------------------------
# Abrufen
# --------------------------------------------------------------------------

@dataclass
class Antwort:
    adresse: str
    art: str
    zeichensatz: str | None
    inhalt: bytes


def _abrufer() -> urllib.request.OpenerDirector:
    """Nur http und https: `build_opener` läse auch file://, wenn eine Seite darauf zeigt."""
    abrufer = urllib.request.OpenerDirector()
    for teil in (urllib.request.ProxyHandler, urllib.request.UnknownHandler,
                 urllib.request.HTTPHandler, urllib.request.HTTPSHandler,
                 urllib.request.HTTPDefaultErrorHandler, urllib.request.HTTPRedirectHandler,
                 urllib.request.HTTPErrorProcessor, urllib.request.HTTPCookieProcessor):
        abrufer.add_handler(teil())
    return abrufer


def rufe_ab(adresse: str, hoechstens: int, von: str | None = None) -> Antwort:
    """Ruft eine Adresse ab. Bricht mit dem Grund ab, wenn keine Antwort kommt.

    `von` ist die Seite, auf der die Adresse steht. Manche Server liefern ein
    Bild nur aus, wenn sie dabeisteht.
    """
    try:
        anfrage = urllib.request.Request(adresse, headers=KOPF | ({"Referer": von} if von else {}))
        with _abrufer().open(anfrage, timeout=ZEITGRENZE) as antwort:
            inhalt = antwort.read(hoechstens + 1)
            if antwort.headers.get("Content-Encoding", "").lower() == "gzip":
                inhalt = gzip.decompress(inhalt)
            if len(inhalt) > hoechstens:
                raise Abbruch(f"größer als {hoechstens // 1_000_000} MB")
            return Antwort(antwort.geturl(), antwort.headers.get_content_type(),
                           antwort.headers.get_content_charset(), inhalt)
    except urllib.error.HTTPError as fehler:
        raise Abbruch(f"antwortet mit {fehler.code} {fehler.reason}") from None
    except urllib.error.URLError as fehler:
        raise Abbruch(f"nicht erreichbar ({fehler.reason})") from None
    except (OSError, EOFError, ValueError, http.client.HTTPException) as fehler:
        raise Abbruch(f"nicht abrufbar ({fehler or type(fehler).__name__})") from None


def zeichensatz(name: str) -> str | None:
    """Pythons Name für einen Zeichensatz, None für einen unbekannten.

    ISO-8859-1 und ASCII heißen auf Webseiten Windows-1252, so liest es jeder Browser.
    """
    try:
        gefunden = codecs.lookup(name).name
    except LookupError:
        return None
    return "cp1252" if gefunden in ("iso8859-1", "ascii") else gefunden


def als_text(antwort: Antwort) -> str:
    """Der Text in dem Zeichensatz, den die Seite nennt."""
    if antwort.inhalt.startswith(b"\xef\xbb\xbf"):
        return antwort.inhalt.decode("utf-8-sig", errors="replace")
    im_kopf = re.search(rb"charset=[\"']?([\w-]+)", antwort.inhalt[:4096], re.I)
    genannt = [zeichensatz(name) for name in
               (antwort.zeichensatz, im_kopf and im_kopf.group(1).decode("ascii", "replace")) if name]
    genannt = [name for name in genannt if name]
    for name in (*genannt, "utf-8"):
        try:
            return antwort.inhalt.decode(name)
        except UnicodeDecodeError:
            pass
    # Kein Zeichensatz passt ganz. Dann gilt der genannte, und nur die kaputten
    # Zeichen gehen verloren.
    return antwort.inhalt.decode((*genannt, "cp1252")[0], errors="replace")


# --------------------------------------------------------------------------
# holen
# --------------------------------------------------------------------------

def hole(wurzel: Path, adresse: str, nach: Path) -> None:
    marker_zum_schreiben(wurzel)
    if not ADRESSE.fullmatch(adresse):
        raise Abbruch(f"{adresse}: eine Adresse beginnt mit http:// oder https://")
    if nach.exists() and (not nach.is_dir() or any(nach.iterdir())):
        raise Abbruch(f"{nach} muss ein neuer oder leerer Ordner sein.")
    if nach.resolve().is_relative_to(wurzel):
        raise Abbruch(f"{nach} liegt in der Rezeptsammlung. Vor der Freigabe kommt nichts hinein.")
    brich_ab_wenn_erfasst(wurzel, adresse)

    try:
        antwort = rufe_ab(als_uri(adresse), SEITE_HOECHSTENS)
    except (Abbruch, ValueError) as grund:
        raise Abbruch(f"{adresse}: {grund}") from None
    if antwort.art not in ("text/html", "application/xhtml+xml"):
        raise Abbruch(f"{adresse}: liefert {antwort.art}, keine Webseite")
    text = als_text(antwort)
    seite = lies_seite(text)
    endgueltig = eigene_adresse(antwort.adresse, seite.kanonisch)
    brich_ab_wenn_erfasst(wurzel, antwort.adresse, endgueltig)
    quelle = quelle_zu(wurzel, endgueltig)

    rezepte, unlesbar = lies_rezeptdaten(seite.json_ld)
    kandidaten = bilder_der_seite(seite, rezepte, antwort.adresse)
    nach.mkdir(parents=True, exist_ok=True)
    # Als UTF-8 mit BOM: Die Kopie öffnet sich ohne den Server, der den
    # Zeichensatz vielleicht nur im Kopf seiner Antwort genannt hat.
    (nach / SEITE).write_bytes(text.encode("utf-8-sig", errors="replace"))
    (nach / SEITENTEXT).write_text("".join(z + "\n" for z in seite.zeilen), encoding="utf-8",
                                   errors="replace")
    geladen, fehlend = lade_bilder(kandidaten[:BILDER_HOECHSTENS], antwort.adresse, nach)
    (nach / SEITENANGABEN).write_text(json.dumps(
        {"adresse": endgueltig, "bilder": [g.datei for g in geladen]},
        ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    teile = urllib.parse.urlsplit(endgueltig)
    print(f"Adresse: {endgueltig}")
    print(f"Titel der Seite: {seite.titel or '–'}")
    print(f"Webseite: {seite.meta.get('og:site_name') or '–'}")
    print(f"Startseite: {teile.scheme}://{teile.netloc}")
    print(f"Sprache: {seite.sprache or '–'}")
    print(f"Quelle: {quelle or f'noch keine für {webseite_von(endgueltig)}'}")
    print(f"Zwischenordner: {nach.resolve()}")
    print(f"  {SEITENTEXT}: der Text der Seite, {len(seite.zeilen)} Zeilen")
    print(f"  {SEITE}: die Seite selbst, für die Sicherungskopie")
    berichte_rezeptdaten(rezepte, unlesbar)
    berichte_bilder(geladen, fehlend, len(kandidaten) - BILDER_HOECHSTENS)
    if seite.uebergangen:
        print(f"\nÜbergangen: {seite.uebergangen} (unter {MINDESTBREITE} Pixel, SVG, eingebettet "
              f"oder in Navigation und Fuß der Seite)")


# --------------------------------------------------------------------------
# Bilder
# --------------------------------------------------------------------------

def bilder_der_seite(seite: Seite, rezepte: list[Rezeptdaten], adresse: str) -> list[Bild]:
    """Jede Bildadresse einmal: erst aus den Rezeptdaten, dann das Vorschaubild, dann der Rest."""
    basis = urllib.parse.urljoin(adresse, seite.basis)
    alle = [b for r in rezepte for b in r.bilder]
    if seite.meta.get("og:image"):
        alle.append(Bild(seite.meta["og:image"], "Vorschaubild"))
    ergebnis: dict[str, Bild] = {}
    for bild in alle + seite.bilder:
        try:
            ziel = als_uri(urllib.parse.urljoin(basis, bild.adresse))
        except ValueError:
            continue
        if not ADRESSE.fullmatch(ziel):
            continue
        erstes = ergebnis.setdefault(ziel, Bild(ziel, bild.fundstelle, bild.text))
        erstes.text = erstes.text or bild.text
    return list(ergebnis.values())


def endung(inhalt: bytes) -> str | None:
    """Die Dateiendung nach dem Inhalt; was der Server behauptet, stimmt nicht immer."""
    if inhalt.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if inhalt.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if inhalt.startswith((b"GIF87a", b"GIF89a")):
        return "gif"
    if inhalt[:4] == b"RIFF" and inhalt[8:12] == b"WEBP":
        return "webp"
    if inhalt[4:12] in (b"ftypavif", b"ftypavis"):
        return "avif"
    return None


@dataclass
class GeladenesBild:
    datei: str
    groesse: int
    bild: Bild


@dataclass
class FehlendesBild:
    bild: Bild
    grund: str


def lade_bilder(kandidaten: list[Bild], von: str, nach: Path
                ) -> tuple[list[GeladenesBild], list[FehlendesBild]]:
    """Lädt die Bilder nach `bild-1.jpg`, `bild-2.png`, …, dasselbe Bild nur einmal."""
    def lade(bild: Bild) -> bytes | str:
        try:
            return rufe_ab(bild.adresse, BILD_HOECHSTENS, von).inhalt
        except Abbruch as grund:
            return str(grund)

    geladen: list[GeladenesBild] = []
    fehlend: list[FehlendesBild] = []
    gesehen: dict[bytes, Bild] = {}
    with ThreadPoolExecutor(max_workers=6) as helfer:
        for bild, inhalt in zip(kandidaten, helfer.map(lade, kandidaten)):
            art = None if isinstance(inhalt, str) else endung(inhalt)
            if art is None:
                fehlend.append(FehlendesBild(bild, inhalt if isinstance(inhalt, str) else
                                             "kein Bild in JPEG, PNG, GIF, WebP oder AVIF"))
            elif inhalt in gesehen:
                gesehen[inhalt].text = gesehen[inhalt].text or bild.text
            else:
                gesehen[inhalt] = bild
                name = f"bild-{len(geladen) + 1}.{art}"
                (nach / name).write_bytes(inhalt)
                geladen.append(GeladenesBild(name, len(inhalt), bild))
    return geladen, fehlend


def berichte_bilder(geladen: list[GeladenesBild], fehlend: list[FehlendesBild],
                    zu_viele: int) -> None:
    print(f"\nBilder im Zwischenordner: {len(geladen)}")
    for g in geladen:
        text = f", „{g.bild.text}“" if g.bild.text else ""
        print(f"  {g.datei}  {max(1, g.groesse // 1000)} kB, {g.bild.fundstelle}{text}")
    if fehlend:
        print(f"\nNicht geladen, {len(fehlend)} {'Bild' if len(fehlend) == 1 else 'Bilder'}:")
        for f in fehlend:
            print(f"  {f.bild.adresse}: {f.grund} ({f.bild.fundstelle})")
    if zu_viele > 0:
        print(f"\nWeitere {zu_viele} Bilder der Seite sind nicht geladen, "
              f"{BILDER_HOECHSTENS} sind die Grenze.")


# --------------------------------------------------------------------------
# uebernehmen
# --------------------------------------------------------------------------

def uebernimm(wurzel: Path, von: Path, kennung: str, nummern: list[int]) -> None:
    """Prüft erst alles und schreibt dann, damit kein halber Import liegen bleibt."""
    marker = marker_zum_schreiben(wurzel)
    prefix, erfasser = zerlege_kennung(kennung) or ("", "")
    if prefix != REZEPT_PREFIX:
        raise Abbruch(f"{kennung} ist nicht die Kennung eines Rezepts, etwa re-010003.")
    verlange_erfasser(marker, erfasser)
    try:
        angaben = json.loads((von / SEITENANGABEN).read_text(encoding="utf-8"))
        vollstaendig = all((von / name).is_file() for name in (SEITE, *angaben["bilder"]))
    except (OSError, ValueError):
        vollstaendig = False
    if not vollstaendig:
        raise Abbruch(f"In {von} liegt keine vollständige Seite von `webseite.py holen`. "
                      f"Die Seite noch einmal holen, in einen neuen Ordner.")
    if len(set(nummern)) != len(nummern):
        raise Abbruch("Ein Bild steht zweimal in --bilder.")
    for nummer in nummern:
        if not 1 <= nummer <= len(angaben["bilder"]):
            raise Abbruch(f"Ein Bild {nummer} gibt es nicht, geholt sind {len(angaben['bilder'])}.")
    for ordner in ("rezepte", "bilder", "sicherungen"):
        for pfad in sorted((wurzel / ordner).glob(f"{kennung}*")):
            raise Abbruch(f"{kennung} ist schon vergeben, es gibt "
                          f"{pfad.relative_to(wurzel).as_posix()}.")

    sicherung = f"sicherungen/{kennung}.html"
    kopien = [(von / SEITE, sicherung)]
    for stelle, nummer in enumerate(nummern, start=1):
        quelle = von / angaben["bilder"][nummer - 1]
        kopien.append((quelle, f"bilder/{kennung}-{stelle}{quelle.suffix}"))
    try:
        for quelle, ziel in kopien:
            (wurzel / ziel).parent.mkdir(exist_ok=True)
            shutil.copyfile(quelle, wurzel / ziel)
    except OSError:
        for _, ziel in kopien:
            (wurzel / ziel).unlink(missing_ok=True)
        raise

    print(f"adresse: {angaben['adresse']}")
    print(f"sicherung: {sicherung}")
    if nummern:
        print(f"bilder: [{', '.join(ziel for _, ziel in kopien[1:])}]")


# --------------------------------------------------------------------------
# Bericht
# --------------------------------------------------------------------------

def berichte_rezeptdaten(rezepte: list[Rezeptdaten], unlesbar: int) -> None:
    if not rezepte:
        print(f"\nKeine strukturierten Rezeptdaten (schema.org als JSON-LD) auf der Seite. "
              f"Das Rezept steht nur in {SEITENTEXT}.")
    if unlesbar:
        was = "1 Block" if unlesbar == 1 else f"{unlesbar} Blöcke"
        print(f"\nNicht lesbar, weil kein gültiges JSON: {was} mit strukturierten Daten.")
    for nr, rezept in enumerate(rezepte, start=1):
        print(f"\nStrukturierte Rezeptdaten (schema.org), Rezept {nr} von {len(rezepte)}:")
        for name, wert in rezept.angaben:
            print(f"{name}: {wert}")
        for name, zeilen in (("recipeIngredient", rezept.zutaten),
                             ("recipeInstructions", rezept.schritte)):
            print(f"{name}:")
            for zeile in zeilen:
                print(f"  {zeile}")


def main() -> int:
    konsole_vorbereiten()
    ap = argparse.ArgumentParser(description="Ein Rezept von einer Webseite")
    befehle = ap.add_subparsers(dest="befehl", required=True)
    h = befehle.add_parser("holen", help="Seite, Text und Bilder in einen Zwischenordner holen")
    h.add_argument("--adresse", required=True, help="die Adresse des Rezepts")
    h.add_argument("--nach", required=True, type=Path,
                   help="Zwischenordner außerhalb der Rezeptsammlung, neu oder leer")
    h.add_argument("--wurzel", type=Path, default=None)
    u = befehle.add_parser("uebernehmen",
                           help="Sicherungskopie und Bilder in die Rezeptsammlung legen")
    u.add_argument("--von", required=True, type=Path, help="der Zwischenordner von `holen`")
    u.add_argument("--kennung", required=True, help="Kennung des Rezepts, etwa re-010003")
    u.add_argument("--bilder", required=True, type=int, nargs="*", metavar="NR",
                   help="die Nummern der Bilder in ihrer Reihenfolge im Rezept, leer für keines")
    u.add_argument("--wurzel", type=Path, default=None)
    a = ap.parse_args()

    try:
        wurzel = finde_sammlung(a.wurzel)
        if a.befehl == "holen":
            hole(wurzel, a.adresse, a.nach)
        else:
            uebernimm(wurzel, a.von, a.kennung, a.bilder)
    except SchonErfasst as grund:
        print(grund, file=sys.stderr)
        return 1
    except (Abbruch, OSError) as grund:
        print(grund, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
