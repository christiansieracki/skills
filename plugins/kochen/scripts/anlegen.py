#!/usr/bin/env python3
"""Legt eine Rezeptsammlung mit Markerdatei und Startstruktur an.

    <python> anlegen.py rezeptsammlung --wurzel ~/Kochen/Rezeptsammlung

Ohne `--wurzel` nimmt das Skript den Ordner, in dem es aufgerufen wird, oder
den nächsten darüber, der schon die Markerdatei trägt.

Vorhandene Dateien werden nie überschrieben. Das Skript kann also gefahrlos ein
zweites Mal laufen, wenn nachträglich ein Ordner fehlt. Es schreibt nichts,
wenn eine vorhandene Markerdatei eine neuere oder keine lesbare Formatversion
trägt.

Einen Haushalt legt es nicht an: Seine Daten liegen in der App (ADR 0004).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kochdaten import (  # noqa: E402
    FORMATVERSION, SAMMLUNG_MARKER, Abbruch, konsole_vorbereiten, lies_marker,
    pruefe_formatversion, schreibe_json, suche_wurzel,
)

ORDNER = ["rezepte", "quellen", "bilder", "sicherungen"]

README = """\
# Rezeptsammlung

Die Rezepte aller Haushalte, mit ihrer Erschließung und ihren Quellen. Alles
ist einfacher Text, jede Datei lässt sich mit jedem Editor öffnen.

| Ordner | Inhalt |
|---|---|
| `rezepte/` | Ein Rezept je Datei, wortgetreu aus seiner Quelle, darüber die Erschließung. |
| `quellen/` | Eine Datei je Buch, Webseite oder Dokument, aus dem Rezepte stammen. |
| `bilder/` | Bilder der Rezepte und Cover der Quellen. |
| `sicherungen/` | Sicherungskopien der Webseiten, von denen Rezepte stammen. |

`rezeptsammlung.json` ist die Markerdatei. Daran erkennt das Plugin die
Rezeptsammlung, und darin stehen die Erfasser mit ihrer Nummer. Bitte nicht
verschieben oder umbenennen.

Dieser Ordner ist maßgeblich. Die App zeigt eine Kopie davon, die das Plugin
hochlädt; geändert wird hier, nicht dort.

Den Rezepttext nicht ändern, auch keine Tippfehler: Er ist die Abschrift
seiner Quelle. Korrigiert wird nur die Erschließung im Kopf der Datei.
"""


def lege_an(wurzel: Path, name: str) -> tuple[list[str], list[str]]:
    """Schreibt Markerdatei, README und Ordner, die noch fehlen."""
    marker = {"formatversion": FORMATVERSION, "name": name, "erfasser": []}
    angelegt: list[str] = []
    da: list[str] = []
    wurzel.mkdir(parents=True, exist_ok=True)
    for datei, schreiben in ((SAMMLUNG_MARKER, lambda p: schreibe_json(p, marker)),
                             ("README.md", lambda p: p.write_text(README, encoding="utf-8"))):
        pfad = wurzel / datei
        if pfad.exists():
            da.append(datei)
        else:
            schreiben(pfad)
            angelegt.append(datei)
    for ordner in ORDNER:
        pfad = wurzel / ordner
        if pfad.is_dir():
            da.append(ordner + "/")
        else:
            pfad.mkdir(parents=True)
            angelegt.append(ordner + "/")
    return angelegt, da


def main() -> int:
    konsole_vorbereiten()
    ap = argparse.ArgumentParser(description="Rezeptsammlung anlegen")
    arten = ap.add_subparsers(dest="art", required=True)
    s = arten.add_parser("rezeptsammlung", help="eine Rezeptsammlung anlegen")
    s.add_argument("--wurzel", type=Path, default=None)
    s.add_argument("--name", default="Rezeptsammlung")
    a = ap.parse_args()

    if a.wurzel is not None:
        wurzel = a.wurzel.expanduser().resolve()
    else:
        wurzel = suche_wurzel() or Path.cwd().resolve()

    marker = wurzel / SAMMLUNG_MARKER
    try:
        if marker.is_file():
            pruefe_formatversion(lies_marker(marker), marker, schreiben=True)
    except Abbruch as grund:
        print(grund, file=sys.stderr)
        return 2
    angelegt, da = lege_an(wurzel, a.name)

    print(f"Wurzel: {wurzel}\n")
    for name in angelegt:
        print(f"  angelegt      {name}")
    for name in da:
        print(f"  war schon da  {name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
