"""Baut künstliche Rezeptsammlungen und Haushalte im Temp-Verzeichnis.

Die Tests rufen die Skripte so auf, wie ein Skill es tut: über die
Kommandozeile, mit `--wurzel` auf einen Ordner hier. Die echten Daten auf
OneDrive werden dabei nie angefasst.

Die Ordner sind absichtlich klein: Markerdatei, eine Quelle je Art und ein
Rezept je Fall. Wer einen weiteren Fall braucht, legt eine Datei dazu, statt
eine bestehende umzubiegen. Alle Namen und Daten sind erfunden.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

SKRIPTE = Path(__file__).resolve().parent.parent / "scripts"

SAMMLUNG_MARKER = "rezeptsammlung.json"
HAUSHALT_MARKER = "haushalt.json"

# Die Formatversion, die dieses Plugin kennt. Sie steht hier noch einmal,
# weil die Tests die Skripte nicht importieren.
FORMATVERSION = 1

SAMMLUNG = {
    "formatversion": FORMATVERSION,
    "name": "Testsammlung",
    "erfasser": [
        {"name": "Erfasserin Eins", "nummer": "01"},
        {"name": "Erfasser Zwei", "nummer": "02"},
    ],
}

HAUSHALT = {
    "formatversion": FORMATVERSION,
    "name": "Testhaushalt",
    "personen": [
        {"name": "Person Eins", "konto": "person.eins@example.com"},
        {"name": "Kind Eins", "konto": None},
    ],
    "mahlzeiten": [
        {"kennung": "abend", "name": "Abendessen", "personen": 2,
         "tage": ["mo", "di", "mi", "do", "fr", "sa", "so"]},
        {"kennung": "mittag", "name": "Mittagessen", "personen": 2,
         "tage": ["sa", "so"]},
    ],
    "grundvorrat": ["Salz", "Pfeffer", "Öl"],
}

QUELLE_BUCH = """\
---
kennung: qu-010001
art: buch
titel: Erfundenes Currybuch
autor: Erna Beispiel
verlag: Testverlag
isbn: "9783161484100"
sprache: de
standort: Regal in der Küche
erfasser: "01"
erfasst: 2026-12-20
---
"""

QUELLE_WEBSEITE = """\
---
kennung: qu-010002
art: webseite
titel: Beispielrezepte
adresse: https://rezepte.example.com
sprache: en
erfasser: "01"
erfasst: 2026-12-20
---
"""

QUELLE_DOKUMENT = """\
---
kennung: qu-020001
art: dokument
titel: Erfundenes Workbook
sprache: en
standort: PDF auf OneDrive
erfasser: "02"
erfasst: 2026-12-20
---
"""

# Ein Rezept aus dem Buch, das jede Prüfung besteht.
REZEPT_BUCH = """\
---
kennung: re-010001
titel: Kichererbsencurry
sprache: de
quelle: qu-010001
seite: 112
portionen: 4
erfasser: "01"
erfasst: 2026-12-20
kueche:
  - de: Indisch
    en: Indian
gerichtart: [hauptgericht]
hauptzutaten:
  - de: Kichererbsen
    en: chickpeas
aufwand: mittel
zeit_aktiv: 20
zeit_gesamt: 45
schlagworte:
  de: [Curry, vegetarisch]
  en: [curry, vegetarian]
zutaten:
  - de: Kichererbsen, gekocht
    en: chickpeas, cooked
    menge: 480
    einheit: g
  - de: Kokosmilch
    en: coconut milk
    menge: 400
    einheit: ml
  - de: Zwiebel
    en: onion
    menge: 1
    einheit: stueck
  - de: Salz
    en: salt
grundrezepte: []
---

# Kichererbsencurry

Die Zwiebel fein hacken und in Öl glasig dünsten. Kichererbsen und
Kokosmilch dazugeben, 20 Minuten köcheln lassen, mit Salz abschmecken.
"""

# Ein Rezept von der Webseite, auf Englisch, mit Sicherungskopie und Bild.
REZEPT_WEBSEITE = """\
---
kennung: re-010002
titel: Coconut Rice
sprache: en
quelle: qu-010002
adresse: https://rezepte.example.com/coconut-rice
sicherung: sicherungen/re-010002.html
portionen: 2
bilder: [bilder/re-010002-1.jpg]
erfasser: "01"
erfasst: 2026-12-20
kueche:
  - de: Thailändisch
    en: Thai
gerichtart: [beilage]
hauptzutaten:
  - de: Reis
    en: rice
aufwand: leicht
zeit_gesamt: 25
schlagworte:
  de: [Reis, Beilage]
  en: [rice, side]
zutaten:
  - de: Jasminreis
    en: jasmine rice
    menge: 200
    einheit: g
  - de: Kokosmilch
    en: coconut milk
    menge: 236.6
    einheit: ml
grundrezepte: [re-010001]
---

# Coconut Rice

Rinse 1 cup of rice, add 1 cup coconut milk and simmer for 15 minutes.
"""

# Ein eigenes Rezept, ohne Quelle im Ordner quellen/.
REZEPT_EIGEN = """\
---
kennung: re-020001
titel: Omas Pfannkuchen
sprache: de
quelle: eigen
portionen: 2
erfasser: "02"
erfasst: 2026-12-20
kueche:
  - de: Deutsch
    en: German
gerichtart: [hauptgericht, dessert]
hauptzutaten:
  - de: Mehl
    en: flour
aufwand: leicht
zeit_gesamt: 30
schlagworte:
  de: [süß]
  en: [sweet]
zutaten:
  - de: Mehl
    en: flour
    menge: 250
    einheit: g
grundrezepte: []
---

Alles verrühren und in der Pfanne ausbacken.
"""


def fuehre_aus(skript: str, *argumente: str | Path, cwd: Path | None = None
               ) -> subprocess.CompletedProcess:
    """Ruft ein Skript des Plugins auf, wie ein Skill es tut."""
    return subprocess.run(
        [sys.executable, str(SKRIPTE / skript), *map(str, argumente)],
        capture_output=True, text=True, encoding="utf-8", cwd=cwd,
    )


def schreibe(pfad: Path, text: str) -> Path:
    pfad.parent.mkdir(parents=True, exist_ok=True)
    pfad.write_text(textwrap.dedent(text), encoding="utf-8")
    return pfad


def schreibe_json(pfad: Path, daten) -> Path:
    return schreibe(pfad, json.dumps(daten, ensure_ascii=False, indent=2) + "\n")


def leerer_ordner(test: unittest.TestCase) -> Path:
    """Ein frischer Ordner im Temp-Verzeichnis, nach dem Test wieder weg."""
    ordner = Path(tempfile.mkdtemp(prefix="kochen-test-"))
    test.addCleanup(shutil.rmtree, ordner, ignore_errors=True)
    return ordner


def inhalt(ordner: Path) -> dict[str, bytes]:
    """Jede Datei unter `ordner` mit ihrem Inhalt, um "nichts geschrieben" zu prüfen."""
    return {str(p.relative_to(ordner)): p.read_bytes()
            for p in sorted(ordner.rglob("*")) if p.is_file()}


def rezeptsammlung(test: unittest.TestCase, marker: dict | None = None,
                   mit_beispielen: bool = True) -> Path:
    """Eine Rezeptsammlung mit drei Quellen und drei Rezepten, die alle bestehen."""
    wurzel = leerer_ordner(test) / "Rezeptsammlung"
    schreibe_json(wurzel / SAMMLUNG_MARKER, SAMMLUNG if marker is None else marker)
    for name in ("rezepte", "quellen", "bilder", "sicherungen", "index", "vormerkungen"):
        (wurzel / name).mkdir(parents=True, exist_ok=True)
    if mit_beispielen:
        schreibe(wurzel / "quellen" / "qu-010001-erfundenes-currybuch.md", QUELLE_BUCH)
        schreibe(wurzel / "quellen" / "qu-010002-beispielrezepte.md", QUELLE_WEBSEITE)
        schreibe(wurzel / "quellen" / "qu-020001-erfundenes-workbook.md", QUELLE_DOKUMENT)
        schreibe(wurzel / "rezepte" / "re-010001-kichererbsencurry.md", REZEPT_BUCH)
        schreibe(wurzel / "rezepte" / "re-010002-coconut-rice.md", REZEPT_WEBSEITE)
        schreibe(wurzel / "rezepte" / "re-020001-omas-pfannkuchen.md", REZEPT_EIGEN)
        schreibe(wurzel / "sicherungen" / "re-010002.html", "<html></html>\n")
        (wurzel / "bilder" / "re-010002-1.jpg").write_bytes(b"\xff\xd8\xff\xd9")
    return wurzel


def haushalt(test: unittest.TestCase, marker: dict | None = None) -> Path:
    """Ein Haushalt mit zwei Personen, zwei Mahlzeiten und Grundvorrat."""
    wurzel = leerer_ordner(test) / "Haushalt"
    schreibe_json(wurzel / HAUSHALT_MARKER, HAUSHALT if marker is None else marker)
    return wurzel


def verstoesse(ausgabe: str) -> list[str]:
    """Die Zeilen, mit denen pruefen.py einen Verstoß meldet."""
    return [z.strip()[2:] for z in ausgabe.splitlines() if z.strip().startswith("- ")]
