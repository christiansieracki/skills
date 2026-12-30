#!/usr/bin/env python3
"""Sucht das Buch, aus dem ein Rezept kommt, unter den Quellen der Rezeptsammlung.

    <python> quelle.py buch --titel "Erfundenes Currybuch" --autor "Erna Beispiel" \\
        --isbn 9783161484100 --seite 112-113

Es nennt die Kennung der Quelle, die dieses Buch schon führt, oder „noch
keine“. Haben beide eine ISBN, entscheidet sie, sonst Titel und Autor. Das
Skript schreibt nichts.

Rückgabe: 0 wenn die Seite noch nicht erfasst ist, 1 wenn es aus diesem Buch
schon ein Rezept von dieser Seite gibt, 2 wenn es nicht ging. Bei 1 und 2 steht
der Grund auf stderr.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from buecher import Buch, isbn_13, seiten  # noqa: E402
from kochdaten import (  # noqa: E402
    Abbruch, SchonErfasst, feld_im_text, finde_sammlung, konsole_vorbereiten,
)
from pruefen import marker_zum_schreiben  # noqa: E402


def quellen_zu(wurzel: Path, buch: Buch) -> dict[str, str]:
    """Kennung und Datei jeder Quelle, die dieses Buch schon führt."""
    ergebnis = {}
    for pfad in sorted((wurzel / "quellen").glob("*.md")):
        text = pfad.read_text(encoding="utf-8", errors="replace")
        gefuehrt = Buch(*(feld_im_text(text, feld) for feld in ("titel", "autor", "isbn")))
        if feld_im_text(text, "art") == "buch" and buch.ist(gefuehrt):
            ergebnis[feld_im_text(text, "kennung")] = pfad.relative_to(wurzel).as_posix()
    return ergebnis


def brich_ab_wenn_erfasst(wurzel: Path, quellen: dict[str, str], seite: str) -> None:
    """Bricht ab, wenn ein Rezept aus einer der Quellen auf einer dieser Seiten steht."""
    erfasst = []
    for pfad in sorted((wurzel / "rezepte").glob("*.md")):
        text = pfad.read_text(encoding="utf-8", errors="replace")
        if (feld_im_text(text, "quelle") in quellen
                and seiten(feld_im_text(text, "seite")) & seiten(seite)):
            erfasst.append(f"{feld_im_text(text, 'kennung')} „{feld_im_text(text, 'titel')}“, "
                           f"Seite {feld_im_text(text, 'seite')}, "
                           f"{pfad.relative_to(wurzel).as_posix()}")
    if erfasst:
        raise SchonErfasst("\n".join([f"Seite {seite} dieses Buchs ist schon erfasst:", *erfasst]))


def suche_buch(wurzel: Path, buch: Buch, seite: str) -> None:
    marker_zum_schreiben(wurzel)
    if buch.isbn and not isbn_13(buch.isbn):
        raise Abbruch(f"{buch.isbn} ist keine gültige ISBN, die Prüfziffer stimmt nicht.")
    for angabe, wert in (("titel", buch.titel), ("autor", buch.autor), ("seite", seite)):
        if not re.search(r"\w", wert):
            raise Abbruch(f"--{angabe} ist leer.")
    quellen = quellen_zu(wurzel, buch)
    brich_ab_wenn_erfasst(wurzel, quellen, seite)
    for kennung, datei in quellen.items():
        print(f"Quelle: {kennung}, {datei}")
    if not quellen:
        print("Quelle: noch keine")


def main() -> int:
    konsole_vorbereiten()
    ap = argparse.ArgumentParser(description="Eine Quelle in der Rezeptsammlung suchen")
    arten = ap.add_subparsers(dest="art", required=True)
    b = arten.add_parser("buch", help="ein Buch suchen und nachsehen, ob die Seite erfasst ist")
    b.add_argument("--titel", required=True)
    b.add_argument("--autor", required=True)
    b.add_argument("--isbn", default="", help="ISBN-10 oder ISBN-13, wenn das Buch eine hat")
    b.add_argument("--seite", required=True, help="Seite des Rezepts, etwa 112 oder 112-113")
    b.add_argument("--wurzel", type=Path, default=None)
    a = ap.parse_args()

    try:
        suche_buch(finde_sammlung(a.wurzel), Buch(a.titel, a.autor, a.isbn), a.seite)
    except SchonErfasst as grund:
        print(grund, file=sys.stderr)
        return 1
    except (Abbruch, OSError) as grund:
        print(grund, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
