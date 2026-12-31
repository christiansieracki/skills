#!/usr/bin/env python3
"""Hält den freigegebenen Rezepttext eines neuen Rezepts fest.

    <python> rezepttext.py festhalten rezepte/re-010003-omas-kaesekuchen.md

Es trägt die `pruefsumme` des Rezepttexts ins Frontmatter ein und lässt den Rest
der Datei, wie er ist. Danach meldet `pruefen.py`, wenn sich der Rezepttext
geändert hat, etwa bei einer Korrektur der Erschließung. Steht schon eine
Prüfsumme da, die nicht mehr passt, ändert es nichts.

Rückgabe: 0 wenn der Rezepttext festgehalten ist, 2 wenn nicht. Dann steht der
Grund auf stderr.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kochdaten import (  # noqa: E402
    Abbruch, FrontmatterFehler, datei_der_sammlung, ende_des_frontmatters, finde_sammlung,
    konsole_vorbereiten, lies_frontmatter, pruefsumme,
)
from pruefen import marker_zum_schreiben  # noqa: E402


def halte_fest(wurzel: Path, datei: str) -> str:
    """Trägt die Prüfsumme ein, wenn sie noch fehlt, und gibt sie zurück."""
    marker_zum_schreiben(wurzel)
    pfad = wurzel / datei
    if not pfad.is_file():
        raise Abbruch(f"{datei} gibt es nicht.")
    # Als Bytes, damit die Zeilenenden der Datei bleiben, wie sie sind.
    try:
        text = pfad.read_bytes().decode("utf-8")
        fm, rumpf = lies_frontmatter(text)
    except UnicodeDecodeError:
        raise Abbruch(f"{datei} ist nicht in UTF-8 gespeichert.") from None
    except FrontmatterFehler as fehler:
        raise Abbruch(f"{datei}: {fehler.stelle}: {fehler.meldung}") from None
    if not rumpf.strip():
        raise Abbruch(f"{datei}: Der Rezepttext fehlt unter dem Frontmatter.")

    summe = pruefsumme(rumpf)
    if fm.get("pruefsumme") is not None:
        if fm["pruefsumme"] != summe:
            raise Abbruch(f"{datei}: Die pruefsumme passt nicht zum Rezepttext. Hat er sich seit "
                          f"dem Import geändert, gehört er wieder in den Wortlaut von damals.")
        return summe
    zeilen = text.split("\n")
    ende = ende_des_frontmatters(zeilen)
    kopf = [z for z in zeilen[:ende] if not z.startswith("pruefsumme:")]
    neu = f'pruefsumme: "{summe}"' + ("\r" if zeilen[ende].endswith("\r") else "")
    pfad.write_bytes("\n".join([*kopf, neu, *zeilen[ende:]]).encode("utf-8"))
    return summe


def main() -> int:
    konsole_vorbereiten()
    ap = argparse.ArgumentParser(description="Den Rezepttext eines Rezepts festhalten")
    befehle = ap.add_subparsers(dest="befehl", required=True)
    f = befehle.add_parser("festhalten", help="die Prüfsumme des Rezepttexts eintragen")
    f.add_argument("datei", type=Path, help="das Rezept, etwa rezepte/re-010003-….md")
    f.add_argument("--wurzel", type=Path, default=None)
    a = ap.parse_args()

    try:
        wurzel = finde_sammlung(a.wurzel, a.datei.resolve().parent)
        datei = datei_der_sammlung(wurzel, a.datei, ab_wurzel=a.wurzel is not None,
                                   ordner=("rezepte",))
        summe = halte_fest(wurzel, datei)
    except (Abbruch, OSError) as grund:
        print(grund, file=sys.stderr)
        return 2
    print(f"Rezepttext festgehalten in {datei}, Prüfsumme {summe}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
