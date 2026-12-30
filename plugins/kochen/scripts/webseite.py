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
es nicht ging. Bei 1 und 2 steht der Grund auf stderr, und es ist nichts
geschrieben.
"""

from __future__ import annotations

import argparse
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
from kochdaten import (  # noqa: E402
    REZEPT_PREFIX, SAMMLUNG_MARKER, Abbruch, finde_sammlung, konsole_vorbereiten,
    zerlege_kennung,
)
from pruefen import ADRESSE, marker_zum_schreiben  # noqa: E402
from rezeptseite import Bild, Rezeptdaten, Seite, lies_rezeptdaten, lies_seite  # noqa: E402

SEITE = "seite.html"
SEITENTEXT = "seite.txt"
ANGABEN = "seite.json"

ZEITGRENZE = 20
SEITE_HOECHSTENS = 20_000_000
BILD_HOECHSTENS = 40_000_000
BILDER_HOECHSTENS = 60

KOPF = {"User-Agent": "Mozilla/5.0 (compatible; kochen-rezeptimport)"}


# Parameter, die nur zählen, woher jemand kam, und an der Seite nichts ändern.
ZAEHLPARAMETER = re.compile(r"utm_\w+|fbclid|gclid|mc_cid|mc_eid", re.I)


class SchonErfasst(Abbruch):
    """Die Adresse gehört zu einem Rezept, das es schon gibt."""


# --------------------------------------------------------------------------
# Adressen
# --------------------------------------------------------------------------

def als_uri(adresse: str) -> str:
    """Die Adresse mit maskierten Umlauten und Leerzeichen, wie ein Abruf sie braucht."""
    teile = urllib.parse.urlsplit(adresse.strip())
    host = teile.netloc if teile.netloc.isascii() else teile.netloc.encode("idna").decode("ascii")
    frei = "%/:@!$&'()*+,;=~?"
    return urllib.parse.urlunsplit((teile.scheme, host, urllib.parse.quote(teile.path, safe=frei),
                                    urllib.parse.quote(teile.query, safe=frei), ""))


def ohne_beiwerk(adresse: str) -> str:
    """Die Adresse ohne Sprungmarke und ohne Zählparameter."""
    teile = urllib.parse.urlsplit(adresse)
    abfrage = "&".join(p for p in teile.query.split("&")
                       if not ZAEHLPARAMETER.fullmatch(p.split("=")[0]))
    return urllib.parse.urlunsplit(teile._replace(query=abfrage, fragment=""))


def webseite_von(adresse: str) -> str:
    """Woran eine Webseite zu erkennen ist: der Host, ohne `www.`."""
    return urllib.parse.urlsplit(adresse).netloc.lower().removeprefix("www.")


def vergleichbar(adresse: str) -> tuple[str, str, str]:
    """Zwei Schreibweisen derselben Adresse ergeben hier dasselbe."""
    try:
        teile = urllib.parse.urlsplit(ohne_beiwerk(als_uri(adresse)))
    except ValueError:
        return "", adresse, ""
    return webseite_von(adresse), urllib.parse.unquote(teile.path).rstrip("/"), teile.query


# --------------------------------------------------------------------------
# Was die Rezeptsammlung schon hat
# --------------------------------------------------------------------------

def feld_im_text(text: str, feld: str) -> str:
    """Ein Feld aus dem rohen Text, damit auch eine Datei mit einem Verstoß an
    anderer Stelle zählt."""
    m = re.search(rf"(?m)^{feld}:[ \t]*(.+?)\s*$", text)
    return m.group(1).strip("\"'") if m else ""


def brich_ab_wenn_erfasst(wurzel: Path, *adressen: str) -> None:
    gesucht = {vergleichbar(a) for a in adressen if a}
    for pfad in sorted((wurzel / "rezepte").glob("*.md")):
        text = pfad.read_text(encoding="utf-8", errors="replace")
        adresse = feld_im_text(text, "adresse")
        if adresse and vergleichbar(adresse) in gesucht:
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


def als_text(antwort: Antwort) -> str:
    """Der Text in dem Zeichensatz, den die Seite nennt."""
    if antwort.inhalt.startswith(b"\xef\xbb\xbf"):
        return antwort.inhalt.decode("utf-8-sig", errors="replace")
    im_kopf = re.search(rb"charset=[\"']?([\w-]+)", antwort.inhalt[:4096], re.I)
    for name in (antwort.zeichensatz, im_kopf and im_kopf.group(1).decode("ascii"), "utf-8"):
        try:
            if name:
                return antwort.inhalt.decode(name)
        except (LookupError, UnicodeDecodeError):
            pass
    return antwort.inhalt.decode("cp1252", errors="replace")


# --------------------------------------------------------------------------
# holen
# --------------------------------------------------------------------------

def hole(wurzel: Path, adresse: str, nach: Path) -> None:
    marker_zum_schreiben(wurzel)
    if not ADRESSE.fullmatch(adresse):
        raise Abbruch(f"{adresse}: eine Adresse beginnt mit http:// oder https://")
    if nach.exists() and (not nach.is_dir() or any(nach.iterdir())):
        raise Abbruch(f"{nach} muss ein neuer oder leerer Ordner sein.")
    brich_ab_wenn_erfasst(wurzel, adresse)

    try:
        antwort = rufe_ab(als_uri(adresse), SEITE_HOECHSTENS)
    except (Abbruch, ValueError) as grund:
        raise Abbruch(f"{adresse}: {grund}") from None
    if antwort.art not in ("text/html", "application/xhtml+xml"):
        raise Abbruch(f"{adresse}: liefert {antwort.art}, keine Webseite")
    text = als_text(antwort)
    seite = lies_seite(text)
    endgueltig = ohne_beiwerk(antwort.adresse)
    try:
        kanonisch = urllib.parse.urljoin(endgueltig, seite.kanonisch)
    except ValueError:
        kanonisch = ""
    brich_ab_wenn_erfasst(wurzel, endgueltig, kanonisch)

    rezepte, unlesbar = lies_rezeptdaten(seite.json_ld)
    kandidaten = bilder_der_seite(seite, rezepte, endgueltig)
    nach.mkdir(parents=True, exist_ok=True)
    # Als UTF-8 mit BOM: Die Kopie öffnet sich ohne den Server, der den
    # Zeichensatz vielleicht nur im Kopf seiner Antwort genannt hat.
    (nach / SEITE).write_bytes(text.encode("utf-8-sig", errors="replace"))
    (nach / SEITENTEXT).write_text("".join(z + "\n" for z in seite.zeilen), encoding="utf-8",
                                   errors="replace")
    geladen, fehlend = lade_bilder(kandidaten[:BILDER_HOECHSTENS], endgueltig, nach)
    (nach / ANGABEN).write_text(json.dumps(
        {"adresse": endgueltig, "bilder": [name for name, _, _ in geladen]},
        ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    teile = urllib.parse.urlsplit(endgueltig)
    quelle = quelle_zu(wurzel, endgueltig)
    print(f"Adresse: {endgueltig}")
    print(f"Titel der Seite: {seite.titel or '–'}")
    print(f"Webseite: {seite.meta.get('og:site_name') or '–'}")
    print(f"Startseite: {teile.scheme}://{teile.netloc}")
    print(f"Sprache: {seite.sprache or '–'}")
    print(f"Quelle: {quelle or 'noch keine für ' + webseite_von(endgueltig)}")
    print(f"Zwischenordner: {nach.resolve()}")
    print(f"  {SEITENTEXT}: der Text der Seite, {len(seite.zeilen)} Zeilen")
    print(f"  {SEITE}: die Seite selbst, für die Sicherungskopie")
    berichte_rezeptdaten(rezepte, unlesbar)
    berichte_bilder(geladen, fehlend, len(kandidaten) - BILDER_HOECHSTENS)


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
        erstes = ergebnis.setdefault(ziel, Bild(ziel, bild.herkunft, bild.text))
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


def lade_bilder(kandidaten: list[Bild], seite: str, nach: Path
                ) -> tuple[list[tuple[str, int, Bild]], list[tuple[Bild, str]]]:
    """Lädt die Bilder nach `bild-1.jpg`, `bild-2.png`, …, dasselbe Bild nur einmal."""
    def lade(bild: Bild) -> bytes | str:
        try:
            return rufe_ab(bild.adresse, BILD_HOECHSTENS, seite).inhalt
        except Abbruch as grund:
            return str(grund)

    geladen: list[tuple[str, int, Bild]] = []
    fehlend: list[tuple[Bild, str]] = []
    gesehen: dict[bytes, Bild] = {}
    with ThreadPoolExecutor(max_workers=6) as helfer:
        for bild, inhalt in zip(kandidaten, helfer.map(lade, kandidaten)):
            art = None if isinstance(inhalt, str) else endung(inhalt)
            if art is None:
                fehlend.append((bild, inhalt if isinstance(inhalt, str) else
                                "kein Bild in JPEG, PNG, GIF, WebP oder AVIF"))
            elif inhalt in gesehen:
                gesehen[inhalt].text = gesehen[inhalt].text or bild.text
            else:
                gesehen[inhalt] = bild
                name = f"bild-{len(geladen) + 1}.{art}"
                (nach / name).write_bytes(inhalt)
                geladen.append((name, len(inhalt), bild))
    return geladen, fehlend


def berichte_bilder(geladen: list[tuple[str, int, Bild]], fehlend: list[tuple[Bild, str]],
                    zu_viele: int) -> None:
    print(f"\nBilder im Zwischenordner: {len(geladen)}")
    for name, groesse, bild in geladen:
        text = f", „{bild.text}“" if bild.text else ""
        print(f"  {name}  {max(1, groesse // 1000)} kB, {bild.herkunft}{text}")
    if fehlend:
        print(f"\nNicht geladen, {len(fehlend)} {'Bild' if len(fehlend) == 1 else 'Bilder'}:")
        for bild, grund in fehlend:
            print(f"  {bild.adresse}: {grund} ({bild.herkunft})")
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
    if erfasser not in {e["nummer"] for e in marker["erfasser"]}:
        raise Abbruch(f"Die Erfassernummer {erfasser} aus {kennung} steht nicht in "
                      f"{SAMMLUNG_MARKER}.")
    if not (von / ANGABEN).is_file():
        raise Abbruch(f"In {von} liegt keine Seite, die `webseite.py holen` geholt hat.")
    angaben = json.loads((von / ANGABEN).read_text(encoding="utf-8"))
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
    for quelle, ziel in kopien:
        (wurzel / ziel).parent.mkdir(exist_ok=True)
        shutil.copyfile(quelle, wurzel / ziel)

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
    except Abbruch as grund:
        print(grund, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
