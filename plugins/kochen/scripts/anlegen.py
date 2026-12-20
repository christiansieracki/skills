#!/usr/bin/env python3
"""Legt eine Rezeptsammlung oder einen Haushalt mit Markerdatei und Startstruktur an.

    <python> anlegen.py rezeptsammlung --wurzel ~/OneDrive/Kochen/Rezeptsammlung
    <python> anlegen.py haushalt --wurzel ~/OneDrive/Kochen/Haushalt \\
        --name "Haushalt Beispiel" --person "Anna=anna@example.com" --person Ben

Ohne `--wurzel` nimmt das Skript den Ordner, in dem es aufgerufen wird, oder
den nächsten darüber, der schon die Markerdatei trägt.

Vorhandene Dateien werden nie überschrieben. Das Skript kann also gefahrlos ein
zweites Mal laufen, wenn nachträglich ein Ordner fehlt. Es schreibt nichts,
wenn eine vorhandene Markerdatei eine neuere oder keine lesbare Formatversion
trägt, und nichts in einen Ordner, der schon die Markerdatei der anderen Art
hat: Rezeptsammlung und Haushalt liegen getrennt (ADR 0003).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kochdaten import (  # noqa: E402
    FORMATVERSION, HAUSHALT_MARKER, SAMMLUNG_MARKER, Abbruch,
    konsole_vorbereiten, lies_marker, pruefe_formatversion, schreibe_json,
    suche_wurzel,
)

SAMMLUNG_ORDNER = ["rezepte", "quellen", "bilder", "sicherungen", "index", "vormerkungen"]
HAUSHALT_ORDNER = ["speiseplan", "kochprotokoll"]

# Die Mahlzeiten eines neuen Haushalts. Jede lässt sich an jedem Tag planen.
MAHLZEITEN = [("fruehstueck", "Frühstück"), ("mittag", "Mittagessen"), ("abend", "Abendessen")]
GRUNDVORRAT =["Salz", "Pfeffer", "Öl"]

SAMMLUNG_README = """\
# Rezeptsammlung

Die Rezepte aller Haushalte, mit ihrer Erschließung und ihren Quellen. Alles
ist einfacher Text, jede Datei lässt sich mit jedem Editor öffnen.

| Ordner | Inhalt |
|---|---|
| `rezepte/` | Ein Rezept je Datei, wortgetreu aus seiner Quelle, darüber die Erschließung. |
| `quellen/` | Eine Datei je Buch, Webseite oder Dokument, aus dem Rezepte stammen. |
| `bilder/` | Bilder der Rezepte und Cover der Quellen. |
| `sicherungen/` | Sicherungskopien der Webseiten, von denen Rezepte stammen. |
| `index/` | Der Index je Erfasser. Wird erzeugt, nie von Hand ändern. |
| `vormerkungen/` | Was die Haushalte zum Import vormerken. |

`rezeptsammlung.json` ist die Markerdatei. Daran erkennen Plugin und App die
Rezeptsammlung, und darin stehen die Erfasser mit ihrer Nummer. Bitte nicht
verschieben oder umbenennen.

Den Rezepttext nicht ändern, auch keine Tippfehler: Er ist die Abschrift
seiner Quelle. Korrigiert wird nur die Erschließung im Kopf der Datei.
"""

HAUSHALT_README = """\
# Haushalt

Die Daten eines Haushalts. Sie gehören diesem Haushalt allein, andere
Haushalte sehen sie nicht.

| Ordner | Inhalt |
|---|---|
| `speiseplan/` | Eine Datei je Tag mit den geplanten Mahlzeiten. |
| `kochprotokoll/` | Eine Datei je Mal, das ein Rezept gekocht wurde, wenn jemand will mit Bewertung. |

`haushalt.json` ist die Markerdatei. Darin stehen die Personen, die
Mahlzeiten mit ihrer Personenzahl und der Grundvorrat. Bitte nicht verschieben
oder umbenennen.
"""


def wurzel_fuer(marker: str, vorgabe: Path | None) -> Path:
    if vorgabe is not None:
        return vorgabe.expanduser().resolve()
    return suche_wurzel(marker) or Path.cwd().resolve()


def darf_schreiben(wurzel: Path, marker_name: str) -> None:
    """Bricht ab, bevor etwas geschrieben ist, wenn der Ordner das nicht zulässt."""
    fremd = HAUSHALT_MARKER if marker_name == SAMMLUNG_MARKER else SAMMLUNG_MARKER
    if (wurzel / fremd).is_file():
        raise Abbruch(
            f"In {wurzel} liegt schon {fremd}. Rezeptsammlung und Haushalt gehören "
            f"in getrennte Ordner, deshalb legt das Skript hier nichts an."
        )
    pfad = wurzel / marker_name
    if pfad.is_file():
        pruefe_formatversion(lies_marker(pfad), pfad, schreiben=True)


def pruefe_personen(personen: list[dict]) -> str | None:
    """Was an den Personen aus --person nicht stimmt, oder None."""
    if not personen:
        return "Ein Haushalt braucht mindestens eine Person: --person Name oder --person Name=Konto"
    for feld, was in (("name", "Name"), ("konto", "Konto")):
        werte = [p[feld] for p in personen if p[feld]]
        doppelt = sorted({w for w in werte if werte.count(w) > 1})
        if doppelt:
            return f"--person nennt {was} {', '.join(doppelt)} mehr als einmal"
    return None


def lege_an(wurzel: Path, marker_name: str, marker: dict, ordner: list[str],
            readme: str) -> tuple[list[str], list[str]]:
    """Schreibt Markerdatei, README und Ordner, die noch fehlen."""
    angelegt: list[str] = []
    da: list[str] = []
    wurzel.mkdir(parents=True, exist_ok=True)
    for name, schreiben in ((marker_name, lambda p: schreibe_json(p, marker)),
                            ("README.md", lambda p: p.write_text(readme, encoding="utf-8"))):
        pfad = wurzel / name
        if pfad.exists():
            da.append(name)
        else:
            schreiben(pfad)
            angelegt.append(name)
    for name in ordner:
        pfad = wurzel / name
        if pfad.is_dir():
            da.append(name + "/")
        else:
            pfad.mkdir(parents=True)
            angelegt.append(name + "/")
    return angelegt, da


def person(text: str) -> dict:
    """`Name` oder `Name=Konto`: eine Person ohne oder mit Microsoft-Konto."""
    name, _, konto = text.partition("=")
    name, konto = name.strip(), konto.strip()
    if not name:
        raise argparse.ArgumentTypeError(f"Person ohne Namen: {text!r}")
    return {"name": name, "konto": konto or None}


def main() -> int:
    konsole_vorbereiten()
    ap = argparse.ArgumentParser(description="Rezeptsammlung oder Haushalt anlegen")
    arten = ap.add_subparsers(dest="art", required=True)

    s = arten.add_parser("rezeptsammlung", help="eine Rezeptsammlung anlegen")
    s.add_argument("--wurzel", type=Path, default=None)
    s.add_argument("--name", default="Rezeptsammlung")

    h = arten.add_parser("haushalt", help="einen Haushalt anlegen")
    h.add_argument("--wurzel", type=Path, default=None)
    h.add_argument("--name", default="Haushalt")
    h.add_argument("--person", type=person, action="append", default=[],
                   help="Name oder Name=Microsoft-Konto, beliebig oft")
    a = ap.parse_args()

    if a.art == "rezeptsammlung":
        marker_name, ordner, readme = SAMMLUNG_MARKER, SAMMLUNG_ORDNER, SAMMLUNG_README
        marker = {"formatversion": FORMATVERSION, "name": a.name, "erfasser": []}
    else:
        marker_name, ordner, readme = HAUSHALT_MARKER, HAUSHALT_ORDNER, HAUSHALT_README
        marker = {
            "formatversion": FORMATVERSION,
            "name": a.name,
            "personen": a.person,
            "mahlzeiten": [{"kennung": kennung, "name": name, "personen": len(a.person)}
                           for kennung, name in MAHLZEITEN],
            "grundvorrat": list(GRUNDVORRAT),
        }

    wurzel = wurzel_fuer(marker_name, a.wurzel)
    try:
        darf_schreiben(wurzel, marker_name)
    except Abbruch as grund:
        print(grund, file=sys.stderr)
        return 2
    # Die Personen braucht nur ein Haushalt, dessen Markerdatei noch fehlt.
    if a.art == "haushalt" and not (wurzel / marker_name).is_file():
        fehler = pruefe_personen(a.person)
        if fehler:
            ap.error(fehler)
    angelegt, da = lege_an(wurzel, marker_name, marker, ordner, readme)

    print(f"Wurzel: {wurzel}\n")
    for name in angelegt:
        print(f"  angelegt      {name}")
    for name in da:
        print(f"  war schon da  {name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
