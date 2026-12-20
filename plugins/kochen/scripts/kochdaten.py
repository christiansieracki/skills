"""Gemeinsames für die Skripte des Koch-Plugins.

Maßgeblich ist `referenzen/DATENMODELL.md`. Was dort steht, prüft und schreibt
dieses Modul; weicht eines vom anderen ab, gilt das Datenmodell.

Nur Standardbibliothek: Die Skripte laufen auf jedem Rechner mit Python, ohne
dass ein Erfasser vorher etwas installiert.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

# Die Formatversion, die dieses Plugin lesen und schreiben kann. Trägt eine
# Markerdatei eine höhere, schreibt kein Skript etwas in ihren Ordner.
FORMATVERSION = 1

SAMMLUNG_MARKER = "rezeptsammlung.json"
HAUSHALT_MARKER = "haushalt.json"

AKTUALISIEREN = "/plugin update kochen@christiansieracki-skills"

# --------------------------------------------------------------------------
# Kontrollierte Werte, wie DATENMODELL.md sie nennt, je mit Deutsch und Englisch
# --------------------------------------------------------------------------

GERICHTARTEN = {
    "hauptgericht": ("Hauptgericht", "main course"),
    "beilage": ("Beilage", "side dish"),
    "vorspeise": ("Vorspeise", "starter"),
    "suppe": ("Suppe", "soup"),
    "salat": ("Salat", "salad"),
    "dessert": ("Dessert", "dessert"),
    "gebaeck": ("Gebäck", "baking"),
    "fruehstueck": ("Frühstück", "breakfast"),
    "snack": ("Snack", "snack"),
    "getraenk": ("Getränk", "drink"),
    "grundrezept": ("Grundrezept", "basic recipe"),
}

AUFWAND = {
    "leicht": ("leicht", "easy"),
    "mittel": ("mittel", "medium"),
    "aufwendig": ("aufwendig", "involved"),
}

EINHEITEN = {
    "g": ("g", "g"),
    "ml": ("ml", "ml"),
    "stueck": ("Stück", "piece"),
}

QUELLENARTEN = {"buch", "webseite", "dokument"}

# Ein Rezept aus dem Kopf eines Erfassers hat keine Quelle im Ordner quellen/.
EIGEN = "eigen"

WOCHE = ["mo", "di", "mi", "do", "fr", "sa", "so"]

REZEPT_PREFIX = "re"
QUELLE_PREFIX = "qu"


# --------------------------------------------------------------------------
# Konsole
# --------------------------------------------------------------------------

def konsole_vorbereiten() -> None:
    """Stellt stdout und stderr auf UTF-8, auch auf Windows-Konsolen mit cp1252.

    Die Ausgabe enthält Umlaute und Rezepttitel in jeder Sprache. Ohne das
    stirbt ein Aufruf unter Windows sonst mit UnicodeEncodeError.
    """
    for strom in (sys.stdout, sys.stderr):
        try:
            strom.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


# --------------------------------------------------------------------------
# Wurzel und Markerdatei
# --------------------------------------------------------------------------

class Abbruch(Exception):
    """Ein Grund, nichts zu tun, im Klartext für den Erfasser."""


def suche_wurzel(marker: str, start: Path | None = None) -> Path | None:
    """Sucht ab `start` aufwärts nach dem Ordner, in dem `marker` liegt.

    Damit ist egal, wie der Ordner heißt und wo OneDrive ihn auf dem Rechner
    ablegt, solange die Markerdatei mitwandert.
    """
    p = (start or Path.cwd()).resolve()
    for kandidat in [p, *p.parents]:
        if (kandidat / marker).is_file():
            return kandidat
    return None


def lies_marker(pfad: Path) -> dict:
    """Liest eine Markerdatei. Bricht ab, wenn sie kein JSON-Objekt ist."""
    try:
        daten = json.loads(pfad.read_text(encoding="utf-8"))
    except json.JSONDecodeError as fehler:
        raise Abbruch(
            f"{pfad.name} ist kein gültiges JSON (Zeile {fehler.lineno}, "
            f"Spalte {fehler.colno}: {fehler.msg})."
        ) from None
    except UnicodeDecodeError:
        raise Abbruch(f"{pfad.name} ist nicht in UTF-8 gespeichert.") from None
    if not isinstance(daten, dict):
        raise Abbruch(f"{pfad.name} muss ein JSON-Objekt sein, mit {{ am Anfang.")
    return daten


def pruefe_formatversion(daten: dict, pfad: Path) -> None:
    """Bricht ab, wenn die Markerdatei eine neuere Formatversion trägt.

    Eine fehlende oder unsinnige Formatversion ist kein Grund zum Abbruch,
    sondern ein Verstoß, den `pruefen.py` meldet.
    """
    version = daten.get("formatversion")
    if isinstance(version, int) and not isinstance(version, bool) and version > FORMATVERSION:
        art = "Die Rezeptsammlung" if pfad.name == SAMMLUNG_MARKER else "Der Haushalt"
        raise Abbruch(
            f"{art} in {pfad.parent} hat die Formatversion {version}. Dieses "
            f"Plugin kennt nur bis Formatversion {FORMATVERSION} und ändert "
            f"deshalb nichts daran.\nBitte zuerst das Plugin aktualisieren:\n"
            f"  {AKTUALISIEREN}"
        )


def schreibe_json(pfad: Path, daten: dict) -> None:
    pfad.write_text(json.dumps(daten, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")


# --------------------------------------------------------------------------
# Frontmatter
# --------------------------------------------------------------------------
#
# Rezepte und Quellen tragen ihr Frontmatter in YAML, damit Obsidian, ein
# Editor und die App es lesen können. Die Standardbibliothek kennt kein YAML,
# deshalb liest dieses Modul eine kleine Teilmenge davon, die das Datenmodell
# beschreibt: Felder mit einem Wert, eingerückte Felder darunter, Listen mit
# `- ` und Listen in eckigen Klammern. Was darüber hinausgeht, ist ein Verstoß
# mit Zeilennummer, nicht ein stilles Missverständnis: ein Wert, der in YAML
# etwas anderes bedeutet als hier, soll gar nicht erst durchgehen.

class FrontmatterFehler(Exception):
    def __init__(self, zeile: int | None, meldung: str):
        super().__init__(meldung)
        self.zeile = zeile
        self.meldung = meldung


_FELD = re.compile(r"(?P<feld>[a-z_][a-z0-9_]*):(?:\s+(?P<wert>.*))?$")
_GANZZAHL = re.compile(r"-?\d+")
_KOMMAZAHL = re.compile(r"-?\d+\.\d+")
# Zeichen, mit denen ein ungequoteter Wert in YAML etwas anderes bedeutet.
_SONDERZEICHEN = tuple("[]{}&*!|>%@`")


def _kommentar_weg(text: str) -> str:
    """Schneidet einen Kommentar ab, der mit ` #` beginnt, außerhalb von Anführungszeichen."""
    in_zeichen = None
    for i, z in enumerate(text):
        if in_zeichen:
            if z == in_zeichen:
                in_zeichen = None
        elif z in "\"'" and (i == 0 or text[i - 1] in " [,"):
            in_zeichen = z
        elif z == "#" and (i == 0 or text[i - 1] in " \t"):
            return text[:i].rstrip()
    return text.rstrip()


def _gequotet(text: str, zeile: int) -> str:
    zeichen = text[0]
    if len(text) < 2 or text[-1] != zeichen:
        raise FrontmatterFehler(zeile, f"Anführungszeichen nicht geschlossen: {text}")
    innen = text[1:-1]
    if zeichen == "'":
        if re.search(r"(?<!')'(?!')", innen.replace("''", "")):
            raise FrontmatterFehler(zeile, f"Einfaches Anführungszeichen mitten im Wert: {text}")
        return innen.replace("''", "'")
    ergebnis, i = [], 0
    while i < len(innen):
        z = innen[i]
        if z == "\\" and i + 1 < len(innen):
            folge = innen[i + 1]
            if folge not in "\"\\n":
                raise FrontmatterFehler(zeile, f"Unbekannte Folge \\{folge} in {text}")
            ergebnis.append("\n" if folge == "n" else folge)
            i += 2
            continue
        if z == '"':
            raise FrontmatterFehler(zeile, f"Anführungszeichen mitten im Wert: {text}")
        ergebnis.append(z)
        i += 1
    return "".join(ergebnis)


def _listenteile(innen: str, zeile: int) -> list[str]:
    teile, aktuell, in_zeichen = [], [], None
    for z in innen:
        if in_zeichen:
            aktuell.append(z)
            if z == in_zeichen:
                in_zeichen = None
        elif z in "\"'" and not "".join(aktuell).strip():
            in_zeichen = z
            aktuell.append(z)
        elif z == ",":
            teile.append("".join(aktuell).strip())
            aktuell = []
        elif z in "[]{}":
            raise FrontmatterFehler(zeile, "Eine Liste in eckigen Klammern darf keine "
                                           "weitere Liste enthalten.")
        else:
            aktuell.append(z)
    if in_zeichen:
        raise FrontmatterFehler(zeile, "Anführungszeichen in der Liste nicht geschlossen.")
    teile.append("".join(aktuell).strip())
    if any(not t for t in teile):
        raise FrontmatterFehler(zeile, "Leerer Eintrag in der Liste in eckigen Klammern.")
    return teile


def _wert(roh: str, zeile: int):
    text = _kommentar_weg(roh.strip())
    if text in ("", "null", "~"):
        return None
    if text[0] in "\"'":
        return _gequotet(text, zeile)
    if text.startswith("["):
        if not text.endswith("]"):
            raise FrontmatterFehler(zeile, f"Liste ohne schließende Klammer: {text}")
        innen = text[1:-1].strip()
        return [_wert(t, zeile) for t in _listenteile(innen, zeile)] if innen else []
    if text.startswith(_SONDERZEICHEN) or text.startswith("- "):
        raise FrontmatterFehler(zeile, f"Ein Wert, der mit {text[0]} beginnt, gehört in "
                                       f"Anführungszeichen: {text}")
    if ": " in text or text.endswith(":"):
        raise FrontmatterFehler(zeile, f"Ein Wert mit Doppelpunkt gehört in "
                                       f"Anführungszeichen: {text}")
    if text in ("true", "false"):
        return text == "true"
    if _GANZZAHL.fullmatch(text):
        return int(text)
    if _KOMMAZAHL.fullmatch(text):
        return float(text)
    return text


def _zeilen(text: str, erste: int) -> list[list]:
    """[Zeilennummer, Einrückung, Inhalt] je Zeile mit Inhalt."""
    zeilen = []
    for nr, zeile in enumerate(text.splitlines(), start=erste):
        if not zeile.strip() or zeile.lstrip().startswith("#"):
            continue
        einrueckung = len(zeile) - len(zeile.lstrip(" "))
        if zeile[einrueckung] == "\t":
            raise FrontmatterFehler(nr, "Eingerückt mit Tabulator. Bitte Leerzeichen nehmen.")
        zeilen.append([nr, einrueckung, zeile.strip()])
    return zeilen


def _ist_listenpunkt(inhalt: str) -> bool:
    return inhalt == "-" or inhalt.startswith("- ")


def _block(zeilen: list[list], i: int, einrueckung: int):
    if _ist_listenpunkt(zeilen[i][2]):
        return _liste(zeilen, i, einrueckung)
    return _abbildung(zeilen, i, einrueckung)


def _kind(zeilen: list[list], i: int, einrueckung: int):
    """Der Wert unter einem Feld ohne Wert in derselben Zeile, ab Zeile i."""
    if i < len(zeilen):
        folge_nr, folge_einr, folge = zeilen[i]
        if folge_einr > einrueckung:
            return _block(zeilen, i, folge_einr)
        if folge_einr == einrueckung and _ist_listenpunkt(folge):
            return _liste(zeilen, i, einrueckung)
    return None, i


def _abbildung(zeilen: list[list], i: int, einrueckung: int):
    ergebnis: dict = {}
    while i < len(zeilen):
        nr, einr, inhalt = zeilen[i]
        if einr < einrueckung:
            break
        if einr > einrueckung:
            raise FrontmatterFehler(nr, "Unerwartet tief eingerückt.")
        if _ist_listenpunkt(inhalt):
            break
        m = _FELD.match(inhalt)
        if not m:
            raise FrontmatterFehler(nr, f"Keine Zeile der Form »feld: wert«: {inhalt}")
        feld = m.group("feld")
        if feld in ergebnis:
            raise FrontmatterFehler(nr, f"Das Feld {feld} steht zweimal da.")
        if m.group("wert") is None or not _kommentar_weg(m.group("wert")):
            ergebnis[feld], i = _kind(zeilen, i + 1, einrueckung)
        else:
            ergebnis[feld] = _wert(m.group("wert"), nr)
            i += 1
    return ergebnis, i


def _liste(zeilen: list[list], i: int, einrueckung: int):
    ergebnis: list = []
    while i < len(zeilen):
        nr, einr, inhalt = zeilen[i]
        if einr != einrueckung or not _ist_listenpunkt(inhalt):
            if einr > einrueckung:
                raise FrontmatterFehler(nr, "Unerwartet tief eingerückt.")
            break
        rest = inhalt[1:].lstrip(" ")
        if not rest:
            wert, i = _kind(zeilen, i + 1, einrueckung)
            ergebnis.append(wert)
        elif _FELD.match(rest):
            # `- feld: wert` beginnt eine Abbildung, deren weitere Felder
            # genau unter `feld` stehen.
            zeilen[i] = [nr, einr + len(inhalt) - len(rest), rest]
            wert, i = _abbildung(zeilen, i, zeilen[i][1])
            ergebnis.append(wert)
        else:
            ergebnis.append(_wert(rest, nr))
            i += 1
    return ergebnis, i


def lies_frontmatter(text: str) -> tuple[dict, str]:
    """Teilt eine Markdown-Datei in Frontmatter und Rumpf.

    Wirft FrontmatterFehler mit der Zeilennummer in der Datei, wenn das
    Frontmatter fehlt oder nicht in die Teilmenge passt.
    """
    text = text.removeprefix("﻿")
    zeilen = text.split("\n")
    if not zeilen or zeilen[0].rstrip("\r") != "---":
        raise FrontmatterFehler(None, "Die Datei beginnt nicht mit einer Zeile ---.")
    for ende, zeile in enumerate(zeilen[1:], start=1):
        if zeile.rstrip("\r") == "---":
            break
    else:
        raise FrontmatterFehler(None, "Die zweite Zeile --- fehlt.")
    kopf = _zeilen("\n".join(zeilen[1:ende]), erste=2)
    daten, i = _abbildung(kopf, 0, 0) if kopf else ({}, 0)
    if i < len(kopf):
        raise FrontmatterFehler(kopf[i][0], "Unerwartet eingerückt oder eine Liste ohne Feld.")
    return daten, "\n".join(zeilen[ende + 1:])
