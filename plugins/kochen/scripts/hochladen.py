#!/usr/bin/env python3
"""Bringt die Rezeptsammlung in die Form, in der sie in die App hochgeladen wird.

    <python> hochladen.py schreiben --nach ORDNER

Je Rezept, Quelle und Bild entsteht eine JSON-Datei in der Form, die das
Datenmodell unter „Was hochgeladen wird“ beschreibt. ORDNER ist neu oder
leer und liegt außerhalb der Rezeptsammlung. In die App schickt das Skript noch
nichts.

Rückgabe: 0 wenn alles geschrieben ist, 2 wenn nicht. Dann steht der Grund auf
stderr, etwa ein Verstoß gegen das Datenmodell, und es ist nichts geschrieben.
"""

from __future__ import annotations

import argparse
import base64
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kochdaten import (  # noqa: E402
    FORMATVERSION, Abbruch, bildart, finde_sammlung, konsole_vorbereiten, rezepttext,
    schreibe_json,
)
from pruefen import Pruefung, lies_dateien, marker_zum_schreiben, pruefe_sammlung  # noqa: E402
from zwischenordner import verlange_neuen_ordner  # noqa: E402

# Was nur den Ordner auf dem Rechner betrifft und nicht in die App kommt.
NUR_IM_ORDNER = {"sicherung", "pruefsumme"}

BILDTYPEN = {"jpg": "image/jpeg", "png": "image/png", "gif": "image/gif",
             "webp": "image/webp", "avif": "image/avif"}

# Mehr passt als Base64-Text nicht in einen Eintrag der Datenbank (ADR 0004).
BILD_IN_DER_APP_HOECHSTENS = 1_490_000


def ohne_leere(wert):
    """Ein Feld ohne Wert heißt im Frontmatter dasselbe wie kein Feld."""
    if isinstance(wert, dict):
        return {feld: ohne_leere(w) for feld, w in wert.items() if w is not None}
    if isinstance(wert, list):
        return [ohne_leere(w) for w in wert]
    return wert


def rezept_form(fm: dict, rumpf: str) -> dict:
    form = {"formatversion": FORMATVERSION, "bilder": [], "grundrezepte": []}
    form |= {feld: wert for feld, wert in ohne_leere(fm).items() if feld not in NUR_IM_ORDNER}
    if "seite" in form:
        form["seite"] = str(form["seite"])
    return form | {"rezepttext": rezepttext(rumpf)}


def quelle_form(fm: dict) -> dict:
    return {"formatversion": FORMATVERSION} | ohne_leere(fm)


def bild_form(wurzel: Path, pfad: str) -> dict:
    inhalt = (wurzel / pfad).read_bytes()
    art = bildart(inhalt)
    if art is None:
        raise Abbruch(f"{pfad} ist kein Bild in JPEG, PNG, GIF, WebP oder AVIF.")
    if len(inhalt) > BILD_IN_DER_APP_HOECHSTENS:
        raise Abbruch(f"{pfad} ist zu groß für die App, erlaubt sind 1,49 MB.")
    return {"formatversion": FORMATVERSION, "pfad": pfad, "typ": BILDTYPEN[art],
            "daten": base64.b64encode(inhalt).decode("ascii")}


def lies_ohne_verstoss(wurzel: Path) -> tuple[list[tuple[dict, str]], list[dict]]:
    """Rezepte und Quellen der Sammlung. Bricht ab, wenn darin etwas nicht stimmt."""
    marker = marker_zum_schreiben(wurzel)
    p = Pruefung(wurzel)
    pruefe_sammlung(p, marker, nur=None)
    if p.verstoesse:
        raise Abbruch("\n".join(["Zuerst die Rezeptsammlung in Ordnung bringen:", *p.zeilen()]))
    return ([*lies_dateien(p, "rezepte").values()],
            [fm for fm, _ in lies_dateien(p, "quellen").values()])


def forme(wurzel: Path) -> dict[str, dict]:
    """Jedes JSON-Objekt, das hochgeladen wird, unter dem Namen seiner Datei."""
    rezepte, quellen = lies_ohne_verstoss(wurzel)
    ergebnis = {f"rezepte/{fm['kennung']}.json": rezept_form(fm, rumpf) for fm, rumpf in rezepte}
    ergebnis |= {f"quellen/{fm['kennung']}.json": quelle_form(fm) for fm in quellen}
    bilder = [bild for fm, _ in rezepte for bild in fm.get("bilder") or []]
    bilder += [fm["cover"] for fm in quellen if "cover" in fm]
    return ergebnis | {f"{pfad}.json": bild_form(wurzel, pfad) for pfad in bilder}


def schreibe(wurzel: Path, nach: Path) -> None:
    verlange_neuen_ordner(wurzel, nach)
    objekte = forme(wurzel)
    try:
        for datei, objekt in objekte.items():
            (nach / datei).parent.mkdir(parents=True, exist_ok=True)
            schreibe_json(nach / datei, objekt)
    except OSError:
        # Der Ordner war neu oder leer, darin liegt nur, was hier entstanden ist.
        for ordner in ("rezepte", "quellen", "bilder"):
            shutil.rmtree(nach / ordner, ignore_errors=True)
        raise
    print(f"{len(objekte)} Dateien geschrieben nach {nach}")


def main() -> int:
    konsole_vorbereiten()
    ap = argparse.ArgumentParser(description="Die Rezeptsammlung in der Form für die App")
    befehle = ap.add_subparsers(dest="befehl", required=True)
    s = befehle.add_parser("schreiben", help="alles, was hochgeladen wird, in einen Ordner schreiben")
    s.add_argument("--nach", required=True, type=Path,
                   help="Ordner außerhalb der Rezeptsammlung, neu oder leer")
    s.add_argument("--wurzel", type=Path, default=None)
    a = ap.parse_args()

    try:
        schreibe(finde_sammlung(a.wurzel), a.nach)
    except (Abbruch, OSError) as grund:
        print(grund, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
