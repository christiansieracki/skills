"""Hält den Beispielordner gültig, gegen den Plugin und App testen.

    <python> -m unittest discover -s plugins/kochen/tests

`beispielordner/rezeptsammlung/` ist eine erfundene Rezeptsammlung,
`beispielordner/hochladen/` das, was das Plugin daraus hochlädt. Das App-Repo
übernimmt beides. Schlägt ein Test hier fehl, passt der Ordner nicht mehr zum
Datenmodell; `beispielordner/README.md` sagt, wie man ihn erneuert.
"""

from __future__ import annotations

import json
import re
import unittest
from collections import defaultdict
from pathlib import Path

from arbeitsordner import fuehre_aus, leerer_ordner

BEISPIEL = Path(__file__).resolve().parent.parent / "beispielordner"
SAMMLUNG = BEISPIEL / "rezeptsammlung"
HOCHLADEN = BEISPIEL / "hochladen"

# Woran zu sehen ist, dass ein Name erfunden ist.
ERFUNDEN = re.compile(r"Beispiel|Example|Erfunden|Invented")
# Für Beispiele reservierte Adressen (RFC 2606).
BEISPIELHOST = re.compile(r"(.+\.)?example\.(com|org|net)")


def eintraege(ordner: Path) -> dict[str, dict]:
    return {p.relative_to(ordner).as_posix(): json.loads(p.read_text(encoding="utf-8"))
            for p in ordner.rglob("*") if p.is_file()}


def texte() -> dict[str, str]:
    """Jede Textdatei im Beispielordner, ohne die Bilder und ihre Abschrift als Base64."""
    return {p.relative_to(BEISPIEL).as_posix(): p.read_text(encoding="utf-8")
            for p in BEISPIEL.rglob("*") if p.is_file() and p.parent.name != "bilder"}


class Vertrag(unittest.TestCase):

    def test_die_rezeptsammlung_entspricht_dem_datenmodell(self):
        lauf = fuehre_aus("pruefen.py", "--wurzel", SAMMLUNG)

        self.assertEqual(lauf.returncode, 0, lauf.stdout + lauf.stderr)

    def test_das_beispiel_fuers_hochladen_ist_aktuell(self):
        frisch = leerer_ordner(self) / "hochladen"
        lauf = fuehre_aus("hochladen.py", "schreiben", "--wurzel", SAMMLUNG, "--nach", frisch)
        self.assertEqual(lauf.returncode, 0, lauf.stderr)

        erwartet, da = eintraege(frisch), eintraege(HOCHLADEN)

        hilfe = "beispielordner/README.md sagt, wie man hochladen/ neu erzeugt"
        self.assertEqual(sorted(da), sorted(erwartet), hilfe)
        for datei in erwartet:
            with self.subTest(datei):
                self.assertEqual(da[datei], erwartet[datei], hilfe)


class Inhalt(unittest.TestCase):
    """Was die Tests der App im Beispielordner brauchen."""

    def setUp(self):
        alle = eintraege(HOCHLADEN)
        self.rezepte = [e for datei, e in alle.items() if datei.startswith("rezepte/")]
        self.quellen = [e for datei, e in alle.items() if datei.startswith("quellen/")]
        self.bilder = [e for datei, e in alle.items() if datei.startswith("bilder/")]

    def einheiten(self) -> dict[str, dict[str, set[str]]]:
        """Je Zutat die Einheiten, in denen deutsche und englische Rezepte sie führen."""
        ergebnis = defaultdict(lambda: defaultdict(set))
        for rezept in self.rezepte:
            for zutat in rezept["zutaten"]:
                if "einheit" in zutat:
                    ergebnis[zutat["de"]][rezept["sprache"]].add(zutat["einheit"])
        return ergebnis

    def test_deutsche_und_englische_rezepte_teilen_zutaten(self):
        geteilt = [e for e in self.einheiten().values() if {"de", "en"} <= e.keys()]

        self.assertTrue(any(e["de"] & e["en"] for e in geteilt),
                        "keine Zutat, die sich über beide Sprachen zusammenzählen lässt")
        self.assertTrue(any(e["de"] != e["en"] for e in geteilt),
                        "keine Zutat, die in beiden Sprachen verschiedene Einheiten hat")

    def test_dieselbe_zutat_steht_im_rezepttext_in_cups_und_in_gramm(self):
        def mit_mehl(sprache: str, muster: str) -> bool:
            return any(r["sprache"] == sprache and re.search(muster, r["rezepttext"])
                       and any(z["de"] == "Mehl" and z["einheit"] == "g" for z in r["zutaten"])
                       for r in self.rezepte)

        self.assertTrue(mit_mehl("de", r"\d+ g Mehl"))
        self.assertTrue(mit_mehl("en", r"cups? (all-purpose )?flour"))

    def test_ein_rezept_verweist_auf_ein_grundrezept(self):
        grundrezepte = {r["kennung"] for r in self.rezepte if "grundrezept" in r["gerichtart"]}

        self.assertTrue(any(set(r["grundrezepte"]) & grundrezepte for r in self.rezepte))

    def test_rezepte_aus_quellen_aller_arten_und_ein_eigenes(self):
        arten = {q["kennung"]: q["art"] for q in self.quellen} | {"eigen": "eigen"}

        self.assertEqual({arten[r["quelle"]] for r in self.rezepte},
                         {"buch", "webseite", "dokument", "eigen"})

    def test_bilder_von_rezepten_und_ein_cover(self):
        pfade = {b["pfad"] for b in self.bilder}

        self.assertTrue(pfade & {bild for r in self.rezepte for bild in r["bilder"]})
        self.assertTrue(pfade & {q.get("cover") for q in self.quellen})


class Erfunden(unittest.TestCase):
    """Keine echten Namen, Mailadressen oder Links (ADR 0002)."""

    def test_namen(self):
        marker = json.loads((SAMMLUNG / "rezeptsammlung.json").read_text(encoding="utf-8"))
        namen = [e["name"] for e in marker["erfasser"]]
        for datei, quelle in eintraege(HOCHLADEN).items():
            if datei.startswith("quellen/"):
                namen += [quelle[feld] for feld in ("titel", "autor", "verlag") if feld in quelle]

        self.assertEqual([name for name in namen if not ERFUNDEN.search(name)], [])

    def test_mailadressen_und_links(self):
        for datei, text in texte().items():
            with self.subTest(datei):
                self.assertNotRegex(text, r"\S@\S")
                hosts = re.findall(r"(?:https?:)?//([^/\s\"'<>):]+)", text)
                self.assertEqual([h for h in hosts if not BEISPIELHOST.fullmatch(h)], [])
                # Auch ohne http davor, etwa www.… oder ein Name mit .de am Ende.
                nackt = re.findall(r"(?i)\b[\w.-]+\.(?:de|com|org|net|at|ch|eu|io|app)\b", text)
                self.assertEqual([h for h in nackt if not BEISPIELHOST.fullmatch(h)], [])

    def test_bilder_tragen_keine_angaben_zur_aufnahme(self):
        for bild in (SAMMLUNG / "bilder").iterdir():
            with self.subTest(bild.name):
                self.assertNotRegex(bild.read_bytes(), rb"Exif\0\0|eXIf|<x:xmpmeta|Photoshop")


if __name__ == "__main__":
    unittest.main()
