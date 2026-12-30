#!/usr/bin/env python3
"""Gibt die Kennung aus, die ein Erfasser als nächste vergibt.

    <python> kennung.py rezept --erfasser 01      # re-010003

Sonst steht nichts auf stdout. Das Skript legt nichts an: Vergeben ist die
Kennung erst, wenn ein Rezept sie trägt. Wer zwei Rezepte schreibt, ruft es
deshalb zweimal auf, jeweils unmittelbar vor dem Schreiben.

Rückgabe: 0 mit Kennung, 2 ohne. Dann steht der Grund auf stderr, etwa ein
Erfasser, der nicht in der Markerdatei steht.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kochdaten import (  # noqa: E402
    KENNUNG, REZEPT_PREFIX, SAMMLUNG_MARKER, Abbruch, erfasser_text, finde_sammlung,
    konsole_vorbereiten,
)
from pruefen import marker_zum_schreiben  # noqa: E402

LETZTE = 9999


def laufende_nummern(wurzel: Path, nummer: str) -> set[int]:
    """Die laufenden Nummern, die im Bereich des Erfassers nicht mehr frei sind.

    Gezählt wird jede Rezeptkennung im Namen und im rohen Text der Rezepte,
    nicht nur das Feld `kennung`: Auch ein Rezept mit unlesbarem Frontmatter
    hat seine, und unter `grundrezepte` kann eine stehen, deren Rezept fehlt.
    """
    ergebnis: set[int] = set()
    for pfad in (wurzel / "rezepte").glob("*.md"):
        text = pfad.name + "\n" + pfad.read_text(encoding="utf-8", errors="replace")
        ergebnis.update(int(m["laufend"]) for m in KENNUNG.finditer(text)
                        if (m["prefix"], m["erfasser"]) == (REZEPT_PREFIX, nummer))
    return ergebnis


def naechste_rezeptkennung(wurzel: Path, nummer: str) -> str:
    """Die höchste laufende Nummer des Erfassers plus eins."""
    marker = marker_zum_schreiben(wurzel)
    if nummer not in {e["nummer"] for e in marker["erfasser"]}:
        raise Abbruch(f"Die Erfassernummer {nummer} steht nicht in {wurzel / SAMMLUNG_MARKER}. "
                      f"Eingetragen sind: {erfasser_text(marker)}")
    laufend = max(laufende_nummern(wurzel, nummer), default=0) + 1
    if laufend > LETZTE:
        raise Abbruch(f"Erfasser {nummer} hat keine Kennung mehr frei, "
                      f"{LETZTE} ist die letzte Nummer.")
    return f"{REZEPT_PREFIX}-{nummer}{laufend:04d}"


def main() -> int:
    konsole_vorbereiten()
    ap = argparse.ArgumentParser(description="Die nächste Kennung eines Erfassers")
    arten = ap.add_subparsers(dest="art", required=True)
    r = arten.add_parser("rezept", help="die Kennung für das nächste Rezept")
    r.add_argument("--erfasser", required=True, help="Erfassernummer, etwa 01")
    r.add_argument("--wurzel", type=Path, default=None)
    a = ap.parse_args()

    try:
        wurzel = finde_sammlung(a.wurzel)
        print(naechste_rezeptkennung(wurzel, a.erfasser))
    except Abbruch as grund:
        print(grund, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
