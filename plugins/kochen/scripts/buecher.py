"""Bücher und ihre Seiten vergleichen.

Nach „Die Quelle“ und „Duplikate“ im Datenmodell. `quelle.py` erkennt danach
ein schon geführtes Buch und ein schon erfasstes Rezept, `pruefen.py` prüft
danach die ganze Sammlung.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

# Wörter, die zwischen zwei Autoren stehen und keiner sind.
KEIN_NAME = {"und", "and", "mit", "with"}

SEITE_FORM = 'eine Seite wie 112, über zwei Seiten "112-113", oder "xii"'

_SEITEN = re.compile(r"(?P<arabisch>[0-9]+)(?:\s*[-–]\s*(?P<arabisch_bis>[0-9]+))?"
                     r"|(?P<roemisch>[ivxlcdm]+)(?:\s*[-–]\s*(?P<roemisch_bis>[ivxlcdm]+))?")
_BEGINNT_MIT_ZAHL = re.compile(r"(?:(?:seiten?|s|pages?|pp?)\b\.?\s*|s)?[0-9]")


def isbn_13(isbn: str) -> str | None:
    """Die ISBN als 13 Ziffern, auch aus einer ISBN-10. None, wenn die Prüfziffer nicht stimmt."""
    ziffern = re.sub(r"[\s‐-―-]", "", isbn).upper()
    if re.fullmatch(r"[0-9]{13}", ziffern):
        return ziffern if _pruefziffer(ziffern[:12]) == ziffern[12] else None
    if re.fullmatch(r"[0-9]{9}[0-9X]", ziffern):
        werte = [10 if z == "X" else int(z) for z in ziffern]
        if sum((10 - i) * w for i, w in enumerate(werte)) % 11 == 0:
            return "978" + ziffern[:9] + _pruefziffer("978" + ziffern[:9])
    return None


def _pruefziffer(zwoelf: str) -> str:
    summe = sum(int(z) * (1 if i % 2 == 0 else 3) for i, z in enumerate(zwoelf))
    return str(-summe % 10)


def _worte(text: str) -> list[str]:
    """Die Wörter ohne Groß- und Kleinschreibung und Satzzeichen."""
    return re.findall(r"\w+", unicodedata.normalize("NFKC", text).casefold())


def gleicher_titel(einer: str, anderer: str) -> bool:
    """Ob zwei Rezepte gleich heißen, auch als „Kichererbsen-Curry“ und „Kichererbsencurry“."""
    return "".join(_worte(einer)) == "".join(_worte(anderer))


def aehnlicher_titel(einer: str, anderer: str) -> bool:
    """Ob der eine Titel im anderen steckt, wie „Pizzateig“ in „Omas Pizzateig“."""
    kurz, lang = sorted(("".join(_worte(einer)), "".join(_worte(anderer))), key=len)
    return bool(kurz) and kurz in lang


@dataclass(frozen=True)
class Buch:
    titel: str
    autor: str
    isbn: str = ""

    def ist(self, anderes: Buch) -> bool:
        """Ob beide dasselbe Buch sind.

        Haben beide eine ISBN, entscheidet sie: Eine andere Ausgabe hat andere
        Seiten. Sonst gelten der Titel und die Namen im Autor. Ihre Reihenfolge
        ist gleich, und es reicht, wenn alle Namen des einen beim anderen stehen.
        """
        eigene, andere = isbn_13(self.isbn), isbn_13(anderes.isbn)
        if eigene and andere:
            return eigene == andere
        if not _worte(self.titel) or _worte(self.titel) != _worte(anderes.titel):
            return False
        namen, andere_namen = self._namen(), anderes._namen()
        return bool(namen and andere_namen) and (namen <= andere_namen or andere_namen <= namen)

    def aehnelt(self, anderes: Buch) -> bool:
        """Ob beide dasselbe Buch sein könnten: Sie teilen einen Namen, oder der eine
        Titel steckt im anderen."""
        titel, anderer_titel = set(_worte(self.titel)), set(_worte(anderes.titel))
        gemeinsam = {name for name in self._namen() & anderes._namen() if len(name) > 1}
        return bool(gemeinsam) or bool(titel and anderer_titel) and (
            titel <= anderer_titel or anderer_titel <= titel)

    def _namen(self) -> set[str]:
        return set(_worte(self.autor)) - KEIN_NAME


def seiten(angabe: str | int) -> set[str] | None:
    """Jede einzelne Seite einer Angabe wie `112`, `112-113` oder `xii`.

    Was nicht mit einer Seitenzahl beginnt, etwa „Einleger A“, zählt als Ganzes.
    None für eine Seitenzahl in anderer Form wie `112f`: Sie ließe sich mit
    keiner anderen vergleichen, und ein Duplikat bliebe unbemerkt.
    """
    text = str(angabe).strip().casefold()
    m = _SEITEN.fullmatch(text)
    if not m:
        return None if not text or _BEGINNT_MIT_ZAHL.match(text) else {text}
    if m["arabisch"]:
        von, bis, art = int(m["arabisch"]), int(m["arabisch_bis"] or m["arabisch"]), ""
    else:
        von, bis, art = _roemisch(m["roemisch"]), _roemisch(m["roemisch_bis"] or m["roemisch"]), "r"
    return {f"{art}{n}" for n in range(von, bis + 1)} or None


def _roemisch(zahl: str) -> int:
    werte = [{"i": 1, "v": 5, "x": 10, "l": 50, "c": 100, "d": 500, "m": 1000}[z] for z in zahl]
    return sum(-w if w < max(werte[i:]) else w for i, w in enumerate(werte))
