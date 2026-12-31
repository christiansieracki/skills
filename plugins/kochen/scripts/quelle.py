#!/usr/bin/env python3
"""Sucht das Buch, aus dem ein Rezept kommt, unter den Quellen der Rezeptsammlung.

    <python> quelle.py buch --titel "Erfundenes Currybuch" --autor "Erna Beispiel" \\
        --isbn 9783161484100 --seite 112-113 --rezept Kichererbsencurry

Es nennt die Kennung der Quelle, die dieses Buch schon führt, oder „noch
keine“ und dazu Bücher, die ihm ähneln. Haben beide eine ISBN, entscheidet sie,
sonst Titel und Autor. Passen dann mehrere Ausgaben, nennt es jede. Das Skript
schreibt nichts.

Rückgabe: 0 wenn das Rezept noch nicht erfasst ist, 1 wenn es aus diesem Buch
auf dieser Seite schon eines mit demselben Titel gibt, 2 wenn es nicht ging. Bei
1 und 2 steht der Grund auf stderr. Ein Rezept mit anderem Titel auf derselben
Seite nennt es hinter der Quelle.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from buecher import SEITE_FORM, Buch, gleicher_titel, isbn_13, seiten  # noqa: E402
from kochdaten import (  # noqa: E402
    Abbruch, SchonErfasst, feld_im_text, finde_sammlung, konsole_vorbereiten,
    rezept_in_worten, rohe_dateien,
)
from pruefen import marker_zum_schreiben  # noqa: E402


def suche_buch(wurzel: Path, buch: Buch, seite: str, rezept: str) -> None:
    marker_zum_schreiben(wurzel)
    if buch.isbn and not isbn_13(buch.isbn):
        raise Abbruch(f"{buch.isbn} ist keine gültige ISBN. Sie hat 10 oder 13 Ziffern, und die "
                      f"Prüfziffer am Ende muss stimmen.")
    for angabe, wert in (("titel", buch.titel), ("autor", buch.autor), ("seite", seite),
                          ("rezept", rezept)):
        if not re.search(r"\w", wert):
            raise Abbruch(f"--{angabe} ist leer.")
    gesucht = verlange_seiten(seite)

    passend, aehnlich = [], []
    for datei, text in rohe_dateien(wurzel, "quellen"):
        if feld_im_text(text, "art") != "buch":
            continue
        kennung = feld_im_text(text, "kennung")
        gefuehrt = Buch(*(feld_im_text(text, feld) for feld in ("titel", "autor", "isbn")))
        if buch.ist(gefuehrt):
            passend.append((f"Quelle: {kennung}, {datei}",
                            *auf_der_seite(wurzel, kennung, gesucht, rezept)))
        elif buch.aehnelt(gefuehrt):
            aehnlich.append(f"Ähnlich: {kennung} „{gefuehrt.titel}“ von {gefuehrt.autor}, {datei}")

    # Passen mehrere Ausgaben, weiß nur der Erfasser, welche er hat. Abgebrochen
    # wird erst, wenn das Rezept aus jeder schon erfasst ist.
    if passend and all(dasselbe for _, dasselbe, _ in passend):
        raise SchonErfasst("\n".join(["Dieses Rezept ist schon erfasst:",
                                      *(r for _, dasselbe, _ in passend for r in dasselbe)]))
    for zeile, dasselbe, andere in passend:
        if dasselbe:
            zeile += f", dieses Rezept schon erfasst: {'; '.join(dasselbe)}"
        elif andere:
            zeile += f", anderes Rezept auf der Seite: {'; '.join(andere)}"
        print(zeile)
    if not passend:
        print("Quelle: noch keine")
        for zeile in aehnlich:
            print(zeile)


def verlange_seiten(seite: str) -> set[str]:
    """Die einzelnen Seiten aus `--seite`. Bricht ab, wenn sie sich nicht vergleichen lassen."""
    gesucht = seiten(seite)
    if gesucht is None:
        raise Abbruch(f"--seite {seite} lässt sich nicht vergleichen, es muss {SEITE_FORM} sein.")
    return gesucht


def steht_auf(text: str, gesucht: set[str]) -> bool:
    """Ob das Rezept in diesem rohen Text auf einer der Seiten steht."""
    return bool((seiten(feld_im_text(text, "seite")) or set()) & gesucht)


def auf_der_seite(wurzel: Path, quelle: str, gesucht: set[str], rezept: str
                  ) -> tuple[list[str], list[str]]:
    """Die Rezepte dieser Quelle auf einer der Seiten: die mit gleichem Titel und die anderen."""
    dasselbe, andere = [], []
    for datei, text in rohe_dateien(wurzel, "rezepte"):
        if feld_im_text(text, "quelle") == quelle and steht_auf(text, gesucht):
            liste = dasselbe if gleicher_titel(feld_im_text(text, "titel"), rezept) else andere
            liste.append(f"{rezept_in_worten(datei, text)}, Seite {feld_im_text(text, 'seite')}")
    return dasselbe, andere


def main() -> int:
    konsole_vorbereiten()
    ap = argparse.ArgumentParser(description="Eine Quelle in der Rezeptsammlung suchen")
    arten = ap.add_subparsers(dest="art", required=True)
    b = arten.add_parser("buch", help="ein Buch suchen und nachsehen, ob die Seite erfasst ist")
    b.add_argument("--titel", required=True)
    b.add_argument("--autor", required=True)
    b.add_argument("--isbn", default="", help="ISBN-10 oder ISBN-13, wenn das Buch eine hat")
    b.add_argument("--seite", required=True, help="Seite des Rezepts, etwa 112 oder 112-113")
    b.add_argument("--rezept", required=True, help="Titel des Rezepts, wie er im Buch steht")
    b.add_argument("--wurzel", type=Path, default=None)
    a = ap.parse_args()

    try:
        suche_buch(finde_sammlung(a.wurzel), Buch(a.titel, a.autor, a.isbn), a.seite,
                   a.rezept)
    except SchonErfasst as grund:
        print(grund, file=sys.stderr)
        return 1
    except (Abbruch, OSError) as grund:
        print(grund, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
