#!/usr/bin/env python3
"""Macht aus Fotos von Buchseiten lesbare Seiten und Bilder für ein Rezept.

    <python> fotos.py aufbereiten IMG_1.heic IMG_2.heic --nach ORDNER
    <python> fotos.py ausschneiden IMG_1.heic --rechteck 8 42 94 88 --nach ORDNER/bild-1.jpg
    <python> fotos.py uebernehmen --kennung re-010003 --bilder ORDNER/bild-1.jpg

`aufbereiten` legt jedes Foto als `seite-1.jpg`, `seite-2.jpg`, … in ORDNER,
einen Zwischenordner außerhalb der Rezeptsammlung: aufrecht, höchstens 2000
Pixel lang und als JPEG, auch aus einem HEIC vom iPhone. Die Fotos selbst
bleiben, wie sie sind.

`ausschneiden` schneidet ein Bild aus dem Foto, nicht aus der verkleinerten
Seite; auch der Ausschnitt ist höchstens 2000 Pixel lang. Das Rechteck sind vier
ganze Zahlen in Prozent der aufrechten Seite: links, oben, rechts, unten. Neben dem Ausschnitt `bild-1.jpg` entsteht
`bild-1-vorschau.jpg`: die Seite mit rotem Rahmen, daneben der Ausschnitt.

Liegt eine Seite danach noch quer, weil das Handy flach über dem Buch lag,
bekommen `aufbereiten` und `ausschneiden` mit `--drehen`, um wie viel Grad sie im
Uhrzeigersinn gedreht wird: 90, 180 oder 270.

`uebernehmen` legt nach der Freigabe die Ausschnitte unter der Kennung des
Rezepts in die Rezeptsammlung und gibt das Feld `bilder` für sein Frontmatter
aus. Mit der Kennung einer Quelle legt es deren Cover ab und gibt `cover` aus.

Das Skript braucht Pillow, für HEIC dazu pillow-heif. Beide sind freiwillig;
fehlt eins, nennt es den Befehl zum Installieren. `uebernehmen` geht ohne.

Rückgabe: 0 wenn es geklappt hat, sonst 2. Dann steht der Grund auf stderr,
und es ist nichts geschrieben.
"""

from __future__ import annotations

import argparse
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kochdaten import (  # noqa: E402
    REZEPT_PREFIX, Abbruch, finde_sammlung, konsole_vorbereiten, zerlege_kennung,
)
from pruefen import marker_zum_schreiben, verlange_erfasser  # noqa: E402
from zwischenordner import (  # noqa: E402
    lege_ab, verlange_ausserhalb, verlange_freie_kennung, verlange_neuen_ordner,
)

LANGE_KANTE = 2000
QUALITAET = 85

# Handys machen Fotos mit 200 Megapixeln. Pillow warnt ab dieser Größe und öffnet
# ab dem Doppelten nichts mehr, voreingestellt schon ab 179 Megapixeln.
PIXEL_WARNGRENZE = 200_000_000

DREHUNGEN = (0, 90, 180, 270)

VORSCHAU = "-vorschau"
VORSCHAU_KANTE = 1200
RAHMEN = (220, 30, 30)

HEIC_ENDUNGEN = {".heic", ".heif"}


# --------------------------------------------------------------------------
# Bilder lesen und schreiben
# --------------------------------------------------------------------------

def _installieren(paket: str) -> str:
    python = "python" if sys.platform == "win32" else "python3"
    return f"Installieren mit:\n  {python} -m pip install {paket}"


def richte_pillow_ein() -> bool:
    """Macht Pillow bereit und bricht ab, wenn es fehlt. Sagt, ob es HEIC öffnen kann."""
    try:
        from PIL import Image, ImageDraw, ImageOps  # noqa: F401  Der Import ist die Prüfung.
    except ImportError:
        raise Abbruch(f"Für Fotos fehlt Pillow. {_installieren('Pillow')}") from None
    Image.MAX_IMAGE_PIXELS = PIXEL_WARNGRENZE
    try:
        from pillow_heif import register_heif_opener
    except ImportError:
        return False
    register_heif_opener()
    return True


def lies_foto(foto: Path, drehen: int = 0):
    """Das Foto, aufrecht und in Farben für ein JPEG.

    Aufrecht steht es nach seiner EXIF-Orientierung. Stimmt die nicht, dreht
    `drehen` es danach noch um so viele Grad im Uhrzeigersinn.
    """
    kann_heic = richte_pillow_ein()
    from PIL import Image, ImageOps

    if not foto.is_file():
        raise Abbruch(f"Das Foto {foto} gibt es nicht.")
    if foto.suffix.lower() in HEIC_ENDUNGEN and not kann_heic:
        raise Abbruch(f"{foto.name} ist ein HEIC, dafür fehlt pillow-heif. "
                      f"{_installieren('pillow-heif')}")
    try:
        with Image.open(foto) as bild:
            farbprofil = None if bild.mode == "CMYK" else bild.info.get("icc_profile")
            aufrecht = fuer_jpeg(ImageOps.exif_transpose(bild))
            if drehen:
                # Pillow dreht gegen den Uhrzeigersinn.
                aufrecht = aufrecht.rotate(-drehen, expand=True)
    # SyntaxError meldet Pillow bei einem PNG mit kaputtem Inhalt.
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        raise Abbruch(f"{foto.name} lässt sich nicht als Bild öffnen.") from None
    # Ohne ihr Farbprofil sähen Fotos vom iPhone blasser aus. Alles andere aus
    # dem EXIF fällt weg, auch der Ort der Aufnahme.
    aufrecht.info = {"icc_profile": farbprofil}
    return aufrecht


def fuer_jpeg(bild):
    """Das Bild in RGB oder Graustufen, die einzigen Farben, die ein JPEG überall zeigt."""
    from PIL import Image

    if bild.mode in ("RGB", "L"):
        return bild
    if bild.mode.startswith("I;16"):
        # Ein Scan mit 16 Bit. convert() allein machte alles über 255 weiß.
        return bild.convert("I").point(lambda wert: wert / 256).convert("L")
    if "A" in bild.getbands() or "transparency" in bild.info:
        # Durchsichtiges wird weiß wie Papier, sonst würde es schwarz.
        papier = Image.new("RGBA", bild.size, "white")
        papier.alpha_composite(bild.convert("RGBA"))
        bild = papier
    return bild.convert("RGB")


def verkleinert(bild, kante: int):
    """Eine Kopie, deren lange Kante höchstens `kante` Pixel misst."""
    kopie = bild.copy()
    kopie.thumbnail((kante, kante))
    return kopie


def als_jpeg(bild) -> bytes:
    puffer = io.BytesIO()
    bild.save(puffer, "JPEG", quality=QUALITAET, optimize=True,
              icc_profile=bild.info.get("icc_profile"))
    return puffer.getvalue()


def schreibe_alle(dateien: dict[Path, bytes]) -> None:
    """Schreibt jede Datei oder keine."""
    geschrieben = []
    try:
        for pfad, inhalt in dateien.items():
            pfad.write_bytes(inhalt)
            geschrieben.append(pfad)
    except OSError:
        for pfad in geschrieben:
            pfad.unlink(missing_ok=True)
        raise


# --------------------------------------------------------------------------
# aufbereiten
# --------------------------------------------------------------------------

def bereite_auf(wurzel: Path, fotos: list[Path], drehen: list[int], nach: Path) -> None:
    marker_zum_schreiben(wurzel)
    verlange_neuen_ordner(wurzel, nach)
    drehen = drehen or [0] * len(fotos)
    if len(drehen) != len(fotos):
        raise Abbruch(f"--drehen braucht je Foto eine Zahl, es sind {len(fotos)} Fotos und "
                      f"{len(drehen)} Zahlen. 0 lässt ein Foto, wie es ist.")
    seiten = {nach / f"seite-{nr}.jpg": als_jpeg(verkleinert(lies_foto(foto, grad), LANGE_KANTE))
              for nr, (foto, grad) in enumerate(zip(fotos, drehen), start=1)}

    nach.mkdir(parents=True, exist_ok=True)
    schreibe_alle(seiten)
    print(f"Zwischenordner: {nach.resolve()}")
    for foto, seite in zip(fotos, seiten):
        print(f"  {seite.name}  aus {foto.name}")


# --------------------------------------------------------------------------
# ausschneiden
# --------------------------------------------------------------------------

def pruefe_rechteck(rechteck: list[int]) -> None:
    links, oben, rechts, unten = rechteck
    for wert in rechteck:
        if not 0 <= wert <= 100:
            raise Abbruch(f"Das Rechteck zählt in Prozent der Seite, von 0 bis 100, nicht {wert}.")
    if links >= rechts:
        raise Abbruch(f"Im Rechteck muss links ({links}) kleiner sein als rechts ({rechts}).")
    if oben >= unten:
        raise Abbruch(f"Im Rechteck muss oben ({oben}) kleiner sein als unten ({unten}).")


def in_pixeln(rechteck: list[int], groesse: tuple[int, int]) -> tuple[int, ...]:
    """Das Rechteck aus Prozent auf einem Bild dieser Größe."""
    breite, hoehe = groesse
    return tuple(round(wert * kante / 100)
                 for wert, kante in zip(rechteck, (breite, hoehe, breite, hoehe)))


def baue_vorschau(seite, ausschnitt, rechteck: list[int]):
    """Links die Seite mit rotem Rahmen um das Rechteck, rechts der Ausschnitt."""
    from PIL import Image, ImageDraw

    links, rechts = (verkleinert(bild, VORSCHAU_KANTE).convert("RGB")
                     for bild in (seite, ausschnitt))
    ImageDraw.Draw(links).rectangle(in_pixeln(rechteck, links.size), outline=RAHMEN, width=5)
    abstand = 30
    vorschau = Image.new("RGB", (links.width + abstand + rechts.width,
                                 max(links.height, rechts.height)), "white")
    vorschau.paste(links, (0, 0))
    vorschau.paste(rechts, (links.width + abstand, 0))
    return vorschau


def schneide_aus(wurzel: Path, foto: Path, rechteck: list[int], drehen: int, nach: Path) -> None:
    pruefe_rechteck(rechteck)
    if nach.suffix != ".jpg":
        raise Abbruch(f"Ein Ausschnitt wird ein JPEG, {nach.name} muss auf .jpg enden.")
    neben = nach.with_name(f"{nach.stem}{VORSCHAU}.jpg")
    if foto.resolve() in (nach.resolve(), neben.resolve()):
        raise Abbruch(f"{foto.name} ist das Foto selbst, der Ausschnitt braucht einen eigenen Namen.")
    verlange_ausserhalb(wurzel, nach)
    seite = lies_foto(foto, drehen)
    links, oben, rechts, unten = in_pixeln(rechteck, seite.size)
    if links == rechts or oben == unten:
        raise Abbruch(f"Das Rechteck ist auf {foto.name} keinen Pixel groß.")
    ausschnitt = verkleinert(seite.crop((links, oben, rechts, unten)), LANGE_KANTE)
    schreibe_alle({nach: als_jpeg(ausschnitt),
                   neben: als_jpeg(baue_vorschau(seite, ausschnitt, rechteck))})
    print(f"Ausschnitt: {nach}, {ausschnitt.width} × {ausschnitt.height} Pixel")
    print(f"Vorschau: {neben}")


# --------------------------------------------------------------------------
# uebernehmen
# --------------------------------------------------------------------------

def uebernimm(wurzel: Path, kennung: str, bilder: list[Path]) -> None:
    """Prüft erst alles und schreibt dann, damit kein halber Import liegen bleibt."""
    marker = marker_zum_schreiben(wurzel)
    prefix, erfasser = zerlege_kennung(kennung) or ("", "")
    if not prefix:
        raise Abbruch(f"{kennung} ist keine Kennung, etwa re-010003 oder qu-010003.")
    verlange_erfasser(marker, erfasser)
    if len({bild.resolve() for bild in bilder}) != len(bilder):
        raise Abbruch("Ein Bild steht zweimal in --bilder.")
    for bild in bilder:
        if not bild.is_file():
            raise Abbruch(f"Das Bild {bild} gibt es nicht.")
        if bild.stem.endswith(VORSCHAU):
            raise Abbruch(f"{bild.name} ist die Vorschau, nicht der Ausschnitt.")
        # Ein Ausschnitt trägt kein EXIF. Ein Foto vom Handy trüge darin den Ort
        # der Aufnahme in die App.
        if bild.suffix != ".jpg" or b"Exif\0\0" in bild.read_bytes()[:65536]:
            raise Abbruch(f"{bild.name} ist kein Ausschnitt. Bilder kommen aus "
                          f"`fotos.py ausschneiden`, auch ein ganzes Foto.")

    if prefix == REZEPT_PREFIX:
        verlange_freie_kennung(wurzel, kennung)
        ziele = [f"bilder/{kennung}-{nr}.jpg" for nr in range(1, len(bilder) + 1)]
        angabe = f"bilder: [{', '.join(ziele)}]"
    else:
        if len(bilder) != 1:
            raise Abbruch(f"Das Cover einer Quelle ist ein Bild, nicht {len(bilder)}.")
        for pfad in sorted((wurzel / "bilder").glob(f"{kennung}-cover.*")):
            raise Abbruch(f"{kennung} hat schon ein Cover, bilder/{pfad.name}.")
        ziele = [f"bilder/{kennung}-cover.jpg"]
        angabe = f"cover: {ziele[0]}"
    lege_ab(wurzel, list(zip(bilder, ziele)))
    print(angabe)


# --------------------------------------------------------------------------

def main() -> int:
    konsole_vorbereiten()
    ap = argparse.ArgumentParser(description="Fotos von Buchseiten für ein Rezept")
    befehle = ap.add_subparsers(dest="befehl", required=True)
    b = befehle.add_parser("aufbereiten", help="Fotos lesbar in einen Zwischenordner legen")
    b.add_argument("fotos", type=Path, nargs="+", help="die Fotos, in der Reihenfolge der Seiten")
    b.add_argument("--nach", required=True, type=Path,
                   help="Zwischenordner außerhalb der Rezeptsammlung, neu oder leer")
    b.add_argument("--drehen", type=int, nargs="+", choices=DREHUNGEN, default=[],
                   help="je Foto, um wie viel Grad im Uhrzeigersinn, wenn eine Seite noch quer liegt")
    s = befehle.add_parser("ausschneiden", help="ein Bild aus einem Foto schneiden")
    s.add_argument("foto", type=Path, help="das Foto, nicht die aufbereitete Seite")
    s.add_argument("--rechteck", required=True, type=int, nargs=4,
                   metavar=("LINKS", "OBEN", "RECHTS", "UNTEN"),
                   help="in Prozent der aufrechten Seite, ganze Zahlen von 0 bis 100")
    s.add_argument("--drehen", type=int, choices=DREHUNGEN, default=0,
                   help="dieselbe Zahl wie beim Aufbereiten dieses Fotos")
    s.add_argument("--nach", required=True, type=Path,
                   help="wohin der Ausschnitt kommt, etwa ORDNER/bild-1.jpg")
    u = befehle.add_parser("uebernehmen", help="Ausschnitte in die Rezeptsammlung legen")
    u.add_argument("--kennung", required=True,
                   help="Kennung des Rezepts, für ein Cover die der Quelle")
    u.add_argument("--bilder", required=True, type=Path, nargs="+",
                   help="die Ausschnitte in ihrer Reihenfolge im Rezept")
    for befehl in (b, s, u):
        befehl.add_argument("--wurzel", type=Path, default=None)
    a = ap.parse_args()

    try:
        wurzel = finde_sammlung(a.wurzel)
        if a.befehl == "aufbereiten":
            bereite_auf(wurzel, a.fotos, a.drehen, a.nach)
        elif a.befehl == "ausschneiden":
            schneide_aus(wurzel, a.foto, a.rechteck, a.drehen, a.nach)
        else:
            uebernimm(wurzel, a.kennung, a.bilder)
    except (Abbruch, OSError) as grund:
        print(grund, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
