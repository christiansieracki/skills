#!/usr/bin/env python3
"""Sucht das Grundrezept, auf das ein Rezepttext verweist.

    <python> grundrezept.py suchen --titel "Garam Masala" --quelle qu-010001 --seite 12
    <python> grundrezept.py suchen --titel "Pizza Dough" --adresse https://…
    <python> grundrezept.py suchen --titel Pizzateig --quelle eigen

Eine Zeile je Fund, und das Skript schreibt nichts:

    Grundrezept: re-010003 „Garam Masala“, rezepte/re-010003-garam-masala.md, Seite 12
    Vielleicht: …    nur Titel oder Seite passt, oder es passen mehrere
    Kandidat: „Garam Masala“, qu-010001 „Erfundenes Currybuch“, Seite 12

Der Kandidat steht da, solange kein Grundrezept feststeht: Er ist noch zu
importieren, wenn auch keines unter „Vielleicht“ gemeint ist. Gesucht wird nur
in der Quelle des Verweises, denn der meint deren Rezept.

Rückgabe: 0 wenn gesucht wurde, 2 wenn nicht. Dann steht der Grund auf stderr.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from adressen import ADRESSE, ohne_beiwerk, vergleichbar, webseite_von  # noqa: E402
from buecher import SEITE_FORM, gleicher_titel, seiten  # noqa: E402
from kochdaten import (  # noqa: E402
    EIGEN, Abbruch, feld_im_text, finde_sammlung, konsole_vorbereiten, rezept_in_worten,
    rohe_dateien,
)
from pruefen import marker_zum_schreiben  # noqa: E402


def suche_in_quelle(wurzel: Path, titel: str, quelle: str, seite: str | None) -> None:
    art, herkunft = EIGEN, "eigenes Rezept"
    if quelle != EIGEN:
        art, name = lies_quelle(wurzel, quelle)
        stelle = (f"Seite {seite}" if seite else
                  "ohne Adresse" if art == "webseite" else "ohne Seite")
        herkunft = f"{quelle} „{name}“, {stelle}"
    gesucht = None
    if seite is not None:
        if art in ("webseite", EIGEN):
            raise Abbruch(f"--seite gibt es nur bei einem Buch oder Dokument, nicht bei {quelle}.")
        gesucht = seiten(seite)
        if gesucht is None:
            raise Abbruch(f"--seite {seite} lässt sich nicht vergleichen, "
                          f"es muss {SEITE_FORM} sein.")

    sicher, vielleicht = [], []
    for datei, text in rohe_dateien(wurzel, "rezepte"):
        if feld_im_text(text, "quelle") != quelle:
            continue
        titel_passt = gleicher_titel(feld_im_text(text, "titel"), titel)
        seite_passt = gesucht is not None and bool(
            (seiten(feld_im_text(text, "seite")) or set()) & gesucht)
        if titel_passt and (seite_passt or gesucht is None):
            sicher.append(fund(datei, text))
        elif titel_passt or seite_passt:
            vielleicht.append(fund(datei, text))
    berichte(sicher, vielleicht, f"„{titel}“, {herkunft}")


def suche_adresse(wurzel: Path, titel: str, adresse: str) -> None:
    if not (ADRESSE.fullmatch(adresse) and vergleichbar(adresse)):
        raise Abbruch(f"--adresse muss mit http:// oder https:// beginnen, steht da: {adresse}")
    sicher, vielleicht = [], []
    for datei, text in rohe_dateien(wurzel, "rezepte"):
        erfasst = feld_im_text(text, "adresse")
        if vergleichbar(erfasst) == vergleichbar(adresse):
            sicher.append(fund(datei, text))
        elif (webseite_von(erfasst) == webseite_von(adresse)
              and gleicher_titel(feld_im_text(text, "titel"), titel)):
            vielleicht.append(fund(datei, text))
    berichte(sicher, vielleicht, f"„{titel}“, {ohne_beiwerk(adresse)}")


def lies_quelle(wurzel: Path, kennung: str) -> tuple[str, str]:
    """Art und Titel einer Quelle."""
    for _, text in rohe_dateien(wurzel, "quellen"):
        if feld_im_text(text, "kennung") == kennung:
            return feld_im_text(text, "art"), feld_im_text(text, "titel")
    raise Abbruch(f"Eine Quelle {kennung} gibt es nicht unter quellen/.")


def fund(datei: str, text: str) -> str:
    seite = feld_im_text(text, "seite")
    stelle = f"Seite {seite}" if seite else feld_im_text(text, "adresse")
    return rezept_in_worten(datei, text) + (f", {stelle}" if stelle else "")


def berichte(sicher: list[str], vielleicht: list[str], kandidat: str) -> None:
    if len(sicher) == 1:
        print(f"Grundrezept: {sicher[0]}")
        return
    for zeile in sicher + vielleicht:
        print(f"Vielleicht: {zeile}")
    print(f"Kandidat: {kandidat}")


def main() -> int:
    konsole_vorbereiten()
    ap = argparse.ArgumentParser(description="Das Grundrezept zu einem Verweis suchen")
    befehle = ap.add_subparsers(dest="befehl", required=True)
    s = befehle.add_parser("suchen", help="nachsehen, ob das Grundrezept erfasst ist")
    s.add_argument("--titel", required=True, help="wie der Verweis das Grundrezept nennt")
    wo = s.add_mutually_exclusive_group(required=True)
    wo.add_argument("--quelle", help=f"Kennung der Quelle, in der es steht, oder {EIGEN}")
    wo.add_argument("--adresse", help="wohin der Verweis auf einer Webseite führt")
    s.add_argument("--seite", default=None, help="Seite, die der Verweis nennt")
    s.add_argument("--wurzel", type=Path, default=None)
    a = ap.parse_args()

    try:
        wurzel = finde_sammlung(a.wurzel)
        marker_zum_schreiben(wurzel)
        if not re.search(r"\w", a.titel):
            raise Abbruch("--titel ist leer.")
        if a.adresse is None:
            suche_in_quelle(wurzel, a.titel, a.quelle, a.seite)
        elif a.seite is not None:
            raise Abbruch("--seite gibt es nur mit --quelle.")
        else:
            suche_adresse(wurzel, a.titel, a.adresse)
    except (Abbruch, OSError) as grund:
        print(grund, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
