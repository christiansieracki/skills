"""PROTOTYP, zum Wegwerfen (#92). Lädt ein erfundenes Rezept mit Bild hoch.

Python mit Standardbibliothek, wie später das Plugin. Beim ersten Mal löst das
Skript eine Einladung ein und legt seinen Zugang im Benutzerordner ab,
außerhalb des Repos.
"""

import argparse
import json
import math
import mimetypes
import platform
import random
import struct
import sys
import time
import urllib.error
import urllib.request
import zlib
from pathlib import Path
from urllib.parse import quote, urldefrag

ZUGANG = Path.home() / ".koch-prototyp-zugang.json"
KENNUNG = "re-990001"
TITEL = "Erfundenes Kichererbsencurry"
INHALT = """Für 4 Portionen.

1 Zwiebel, 2 Dosen Kichererbsen, 1 Dose Kokosmilch, 2 EL Currypulver.

Die Zwiebel fein hacken und glasig dünsten, Curry kurz mitrösten, den Rest
dazugeben und 20 Minuten köcheln lassen."""


def anfrage(basis, methode, pfad, daten, art="application/json", zugang=None):
    # Eigener Name, weil Cloudflare den von urllib auf manchen Seiten abweist.
    kopf = {"Content-Type": art, "User-Agent": "koch-prototyp"}
    if zugang:
        kopf["Authorization"] = f"Bearer {zugang}"
    if art == "application/json":
        daten = json.dumps(daten).encode("utf-8")
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(
            urllib.request.Request(basis + pfad, data=daten, headers=kopf, method=methode), timeout=60
        ) as antwort:
            ergebnis = json.load(antwort)
    except urllib.error.HTTPError as e:
        sys.exit(f"{methode} {pfad.split('?')[0]}: HTTP {e.code} {e.read()[:300].decode('utf-8', 'replace')}")
    except urllib.error.URLError as e:
        sys.exit(f"{methode} {pfad.split('?')[0]}: {e.reason}")
    print(f"{methode} {pfad.split('?')[0]}: {len(daten)} Byte in {time.perf_counter() - start:.1f} s")
    return ergebnis


def erfundenes_bild(kilobyte):
    """Ein PNG mit einer Schüssel; das Rauschen lässt sich nicht packen und bestimmt die Größe."""
    seite = int(math.sqrt(kilobyte * 1000 / 3))
    zufall = random.Random(92)
    zeilen = bytearray()
    for y in range(seite):
        zeilen.append(0)
        for x in range(seite):
            innen = math.hypot(x - seite / 2, y - seite / 2) < seite * 0.4
            farbe = (190, 120, 0) if innen else (40, 70, 100)
            zeilen += bytes(k + zufall.getrandbits(6) for k in farbe)

    def block(art, inhalt):
        return struct.pack(">I", len(inhalt)) + art + inhalt + struct.pack(">I", zlib.crc32(art + inhalt))

    return (
        b"\x89PNG\r\n\x1a\n"
        + block(b"IHDR", struct.pack(">IIBBBBB", seite, seite, 8, 2, 0, 0, 0))
        + block(b"IDAT", zlib.compress(bytes(zeilen), 1))
        + block(b"IEND", b"")
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--einladung", help="Link aus `node werkzeug.mjs einladen`, nur beim ersten Mal")
    p.add_argument("--bild", type=Path, help="eigenes Bild statt des erfundenen, unter 1,49 MB")
    p.add_argument("--bild-kb", type=int, default=400, help="ungefähre Größe des erfundenen Bilds (Vorgabe: 400)")
    p.add_argument("--kennung", default=KENNUNG, help=f"Vorgabe: {KENNUNG}")
    a = p.parse_args()

    if a.einladung:
        basis, teil = urldefrag(a.einladung)
        basis = basis.rstrip("/")
        antwort = anfrage(basis, "POST", "/api/einloesen",
                          {"einladung": teil.removeprefix("einladung="), "geraet": f"Skript auf {platform.system()}"})
        ZUGANG.write_text(json.dumps({"adresse": basis, "zugang": antwort["zugang"]}), encoding="utf-8")
    if not ZUGANG.exists():
        sys.exit("Noch kein Zugang. Erst `node werkzeug.mjs einladen Erna`, dann mit --einladung LINK aufrufen.")
    gemerkt = json.loads(ZUGANG.read_text(encoding="utf-8"))
    basis, zugang = gemerkt["adresse"], gemerkt["zugang"]

    if a.bild:
        daten, endung = a.bild.read_bytes(), a.bild.suffix.lower()
        art = mimetypes.types_map.get(endung, "application/octet-stream")
    else:
        daten, endung, art = erfundenes_bild(a.bild_kb), ".png", "image/png"

    anfrage(basis, "PUT", f"/api/rezepte/{quote(a.kennung)}", {"titel": TITEL, "inhalt": INHALT}, zugang=zugang)
    anfrage(basis, "PUT", f"/api/bilder/{quote(a.kennung + endung)}?rezept={quote(a.kennung)}", daten, art, zugang)
    print(f"{a.kennung} ist hochgeladen. In der App „Rezepte holen“ antippen.")


if __name__ == "__main__":
    main()
