"""Adressen von Webseiten: vergleichen, säubern, einer Webseite zuordnen.

Nach „Duplikate“ und „Die Quelle“ im Datenmodell. `webseite.py` bricht danach
einen Import ab, `pruefen.py` prüft danach die ganze Sammlung.
"""

from __future__ import annotations

import re
import urllib.parse

ADRESSE = re.compile(r"https?://\S+")

# Parameter, die nur zählen, woher jemand kam, und an der Seite nichts ändern.
# Die Liste steht auch im Datenmodell.
ZAEHLPARAMETER = re.compile(
    r"utm_\w+|_ga|_gl|dclid|fbclid|gbraid|gclid|igsh|igshid|mc_cid|mc_eid|msclkid"
    r"|srsltid|wbraid|yclid", re.I)


def als_uri(adresse: str) -> str:
    """Die Adresse mit maskierten Umlauten und Leerzeichen, wie ein Abruf sie braucht."""
    teile = urllib.parse.urlsplit(adresse.strip())
    host = teile.netloc if teile.netloc.isascii() else teile.netloc.encode("idna").decode("ascii")
    frei = "%/:@!$&'()*+,;=~?"
    return urllib.parse.urlunsplit((teile.scheme, host, urllib.parse.quote(teile.path, safe=frei),
                                    urllib.parse.quote(teile.query, safe=frei), ""))


def ohne_beiwerk(adresse: str) -> str:
    """Die Adresse ohne Sprungmarke und ohne Zählparameter."""
    teile = urllib.parse.urlsplit(adresse)
    abfrage = "&".join(p for p in teile.query.split("&")
                       if not ZAEHLPARAMETER.fullmatch(p.split("=")[0]))
    return urllib.parse.urlunsplit(teile._replace(query=abfrage, fragment=""))


def webseite_von(adresse: str) -> str | None:
    """Woran eine Webseite zu erkennen ist: der Host, ohne `www.`. None ohne lesbaren Host."""
    try:
        return urllib.parse.urlsplit(adresse).netloc.lower().removeprefix("www.") or None
    except ValueError:
        return None


def vergleichbar(adresse: str) -> tuple[str, str, str] | None:
    """Zwei Schreibweisen derselben Adresse ergeben hier dasselbe; None, wenn sie keine ist."""
    try:
        teile = urllib.parse.urlsplit(ohne_beiwerk(als_uri(adresse)))
    except ValueError:
        return None
    webseite = webseite_von(urllib.parse.urlunsplit(teile))
    return webseite and (webseite, urllib.parse.unquote(teile.path).rstrip("/"), teile.query)


def eigene_adresse(abgerufen: str, kanonisch: str) -> str:
    """Die Adresse, unter der ein Rezept geführt wird.

    Das ist die, die die Seite selbst als ihre angibt: Druckansicht und
    Handyfassung nennen dort dieselbe. Zeigt die Angabe auf eine andere
    Webseite oder nur auf die Startseite, bleibt es bei der abgerufenen.
    """
    abgerufen = ohne_beiwerk(abgerufen)
    try:
        ziel = ohne_beiwerk(als_uri(urllib.parse.urljoin(abgerufen, kanonisch)))
        pfad = urllib.parse.urlsplit(ziel).path
    except ValueError:
        return abgerufen
    gleich = ADRESSE.fullmatch(ziel) and webseite_von(ziel) == webseite_von(abgerufen)
    return ziel if kanonisch and gleich and pfad.strip("/") else abgerufen
