"""Bücher und ihre Seiten vergleichen.

Nach „Die Quelle“ und „Duplikate“ im Datenmodell. `quelle.py` erkennt danach
ein schon geführtes Buch und eine schon erfasste Seite, `pruefen.py` prüft
danach die ganze Sammlung.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

# Wörter, die zwischen zwei Autoren stehen und keiner sind.
KEIN_NAME = {"und", "and", "mit", "with"}

_SEITE = r"(?:\d+|[ivxlcdm]+)"
_SEITEN = re.compile(rf"(?P<von>{_SEITE})(?:\s*[-–]\s*(?P<bis>{_SEITE}))?")
_VOR_DER_SEITE = re.compile(r"(?:seiten?|s|pages?|pp?)\b\.?\s*")


def isbn_13(isbn: str) -> str | None:
    """Die ISBN als 13 Ziffern, auch aus einer ISBN-10. None, wenn die Prüfziffer nicht stimmt."""
    ziffern = re.sub(r"[\s-]", "", isbn).upper()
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


@dataclass(frozen=True)
class Buch:
    titel: str
    autor: str
    isbn: str = ""

    def ist(self, anderes: Buch) -> bool:
        """Ob beide dasselbe Buch sind.

        Haben beide eine ISBN, entscheidet sie: Eine andere Ausgabe hat andere
        Seiten. Sonst gelten Titel und Autor. Der Nachname darf vorn stehen, und
        von mehreren Autoren darf einer fehlen.
        """
        eigene, andere = isbn_13(self.isbn), isbn_13(anderes.isbn)
        if eigene and andere:
            return eigene == andere
        if not _worte(self.titel) or _worte(self.titel) != _worte(anderes.titel):
            return False
        namen, andere_namen = (set(_worte(b.autor)) - KEIN_NAME for b in (self, anderes))
        return bool(namen and andere_namen) and (namen <= andere_namen or andere_namen <= namen)


def seiten(angabe: str | int) -> set[str]:
    """Jede einzelne Seite einer Angabe: `112`, `112-113`, `xii`, `112, 115`.

    Was keine Seitenzahl ist, etwa „Einleger A“, zählt als Ganzes.
    """
    ergebnis: set[str] = set()
    for teil in str(angabe).casefold().split(","):
        teil = _VOR_DER_SEITE.sub("", teil.strip(), count=1)
        m = _SEITEN.fullmatch(teil)
        if not m:
            ergebnis.add(teil)
            continue
        von, bis = m["von"], m["bis"] or m["von"]
        ergebnis |= {von, bis}
        if von.isdecimal() and bis.isdecimal():
            ergebnis |= {str(n) for n in range(int(von), int(bis) + 1)}
    return ergebnis - {""}
