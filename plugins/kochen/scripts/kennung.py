#!/usr/bin/env python3
"""Gibt die Kennung aus, die ein Erfasser als nächste vergibt.

    <python> kennung.py rezept --erfasser 01      # re-010003
    <python> kennung.py quelle --erfasser 01      # qu-010003

Sonst steht nichts auf stdout. Das Skript legt nichts an: Vergeben ist die
Kennung erst, wenn eine Datei sie trägt. Wer zwei Rezepte schreibt, ruft es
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
    KENNUNG, QUELLE_PREFIX, REZEPT_PREFIX, SAMMLUNG_MARKER, Abbruch, erfasser_text,
    finde_sammlung, konsole_vorbereiten,
)
from pruefen import marker_zum_schreiben  # noqa: E402

LETZTE = 9999


def laufende_nummern(wurzel: Path, prefix: str, nummer: str) -> set[int]:
    """Die laufenden Nummern, die im Bereich des Erfassers nicht mehr frei sind.

    Gezählt wird jede Kennung im Namen einer Datei und im rohen Text der
    Rezepte und Quellen, nicht nur das Feld `kennung`: Auch ein Rezept mit
    unlesbarem Frontmatter hat seine, unter `grundrezepte` und `quelle` kann
    eine stehen, deren Datei fehlt, und ein abgebrochener Import kann Bilder
    oder eine Sicherungskopie hinterlassen haben.
    """
    texte = []
    for ordner in ("rezepte", "quellen", "bilder", "sicherungen"):
        for pfad in (wurzel / ordner).glob("*"):
            texte.append(pfad.name)
            if ordner in ("rezepte", "quellen") and pfad.suffix == ".md":
                texte.append(pfad.read_text(encoding="utf-8", errors="replace"))
    return {int(m["laufend"]) for text in texte for m in KENNUNG.finditer(text)
            if (m["prefix"], m["erfasser"]) == (prefix, nummer)}


def naechste_kennung(wurzel: Path, prefix: str, nummer: str) -> str:
    """Die höchste laufende Nummer des Erfassers plus eins."""
    marker = marker_zum_schreiben(wurzel)
    if nummer not in {e["nummer"] for e in marker["erfasser"]}:
        raise Abbruch(f"Die Erfassernummer {nummer} steht nicht in {wurzel / SAMMLUNG_MARKER}. "
                      f"Eingetragen sind: {erfasser_text(marker)}")
    laufend = max(laufende_nummern(wurzel, prefix, nummer), default=0) + 1
    if laufend > LETZTE:
        raise Abbruch(f"Erfasser {nummer} hat keine Kennung mehr frei, "
                      f"{LETZTE} ist die letzte Nummer.")
    return f"{prefix}-{nummer}{laufend:04d}"


def main() -> int:
    konsole_vorbereiten()
    ap = argparse.ArgumentParser(description="Die nächste Kennung eines Erfassers")
    arten = ap.add_subparsers(dest="art", required=True)
    for art, prefix, hilfe in (
            ("rezept", REZEPT_PREFIX, "die Kennung für das nächste Rezept"),
            ("quelle", QUELLE_PREFIX, "die Kennung für die nächste Quelle")):
        b = arten.add_parser(art, help=hilfe)
        b.add_argument("--erfasser", required=True, help="Erfassernummer, etwa 01")
        b.add_argument("--wurzel", type=Path, default=None)
        b.set_defaults(prefix=prefix)
    a = ap.parse_args()

    try:
        wurzel = finde_sammlung(a.wurzel)
        print(naechste_kennung(wurzel, a.prefix, a.erfasser))
    except Abbruch as grund:
        print(grund, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
