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
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kochdaten import (  # noqa: E402
    REZEPT_PREFIX, SAMMLUNG_MARKER, Abbruch, erfasser_text, finde_sammlung,
    kennung_am_dateinamen, konsole_vorbereiten,
)
from pruefen import marker_zum_schreiben  # noqa: E402

LETZTE = 9999
KENNUNG_IM_KOPF = re.compile(r"^kennung:\s*[\"']?([a-z]{2}-\d{6})", re.MULTILINE)


def vergebene_kennungen(ordner: Path) -> set[str]:
    """Jede Kennung in `ordner`, aus dem Dateinamen und aus der Zeile `kennung:`.

    Die Zeile wird im rohen Text gesucht, nicht über das Frontmatter: Auch ein
    Rezept, dessen Frontmatter gerade nicht lesbar ist, hat seine Kennung.
    """
    ergebnis: set[str] = set()
    for pfad in ordner.glob("*.md"):
        am_namen = kennung_am_dateinamen(pfad.name)
        if am_namen:
            ergebnis.add(am_namen)
        ergebnis.update(KENNUNG_IM_KOPF.findall(pfad.read_text(encoding="utf-8", errors="replace")))
    return ergebnis


def naechste_kennung(wurzel: Path, prefix: str, ordner: str, nummer: str) -> str:
    """Die höchste laufende Nummer des Erfassers plus eins.

    Eine Lücke bleibt frei: Auf ein gelöschtes Rezept kann noch etwas zeigen.
    """
    marker = marker_zum_schreiben(wurzel)
    if nummer not in {e["nummer"] for e in marker["erfasser"]}:
        raise Abbruch(f"Die Erfassernummer {nummer} steht nicht in {wurzel / SAMMLUNG_MARKER}. "
                      f"Eingetragen sind: {erfasser_text(marker)}")
    bereich = f"{prefix}-{nummer}"
    laufend = max((int(k.removeprefix(bereich)) for k in vergebene_kennungen(wurzel / ordner)
                   if k.startswith(bereich)), default=0) + 1
    if laufend > LETZTE:
        raise Abbruch(f"Der Bereich {bereich} ist voll, {LETZTE} ist die letzte Nummer.")
    return f"{bereich}{laufend:04d}"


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
        print(naechste_kennung(wurzel, REZEPT_PREFIX, "rezepte", a.erfasser))
    except Abbruch as grund:
        print(grund, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
