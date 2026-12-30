#!/usr/bin/env python3
"""Trägt einen neuen Erfasser in die Markerdatei der Rezeptsammlung ein.

    <python> erfasser.py eintragen --name Erna --nummer 01

Die Erfassernummer sind zwei Ziffern. Sie steht danach in jeder Kennung, die
der Erfasser vergibt. Eine Nummer oder ein Name, den es schon gibt, wird
abgelehnt.

Rückgabe: 0 wenn eingetragen, 2 wenn nicht. Dann hat sich nichts geändert.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kochdaten import (  # noqa: E402
    SAMMLUNG_MARKER, Abbruch, erfasser_text, finde_sammlung, konsole_vorbereiten,
    schreibe_json,
)
from pruefen import marker_zum_schreiben, verstoesse_im_marker  # noqa: E402


def trage_ein(wurzel: Path, name: str, nummer: str) -> None:
    """Hängt den Erfasser an, wenn die Markerdatei danach noch besteht."""
    marker = marker_zum_schreiben(wurzel)
    schon_da = erfasser_text(marker)
    marker["erfasser"].append({"name": name, "nummer": nummer})
    zeilen = verstoesse_im_marker(wurzel, marker)
    if zeilen:
        raise Abbruch("\n".join(["Nicht eingetragen:", *zeilen,
                                 f"Eingetragen sind bisher: {schon_da}"]))
    schreibe_json(wurzel / SAMMLUNG_MARKER, marker)


def main() -> int:
    konsole_vorbereiten()
    ap = argparse.ArgumentParser(description="Erfasser der Rezeptsammlung")
    befehle = ap.add_subparsers(dest="befehl", required=True)
    e = befehle.add_parser("eintragen", help="einen neuen Erfasser eintragen")
    e.add_argument("--name", required=True)
    e.add_argument("--nummer", required=True, help="Erfassernummer, zwei Ziffern, etwa 01")
    e.add_argument("--wurzel", type=Path, default=None)
    a = ap.parse_args()

    try:
        wurzel = finde_sammlung(a.wurzel)
        name = a.name.strip()
        trage_ein(wurzel, name, a.nummer)
    except Abbruch as grund:
        print(grund, file=sys.stderr)
        return 2
    print(f"Eingetragen in {wurzel / SAMMLUNG_MARKER}: {name}, Erfassernummer {a.nummer}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
