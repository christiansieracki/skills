"""Prüft `grundrezept.py` gegen künstliche Rezeptsammlungen.

    <python> -m unittest discover -s plugins/kochen/tests

Zur Rezeptsammlung aus `arbeitsordner.py` kommt ein Grundrezept: „Garam
Masala“, Seite 12 im Erfundenen Currybuch.
"""

from __future__ import annotations

import unittest

from arbeitsordner import (
    FORMATVERSION, REZEPT_BUCH, REZEPT_EIGEN, SAMMLUNG, fuehre_aus, inhalt, rezeptsammlung,
    schreibe,
)

BUCH = "qu-010001"
WEBSEITE = "qu-010002"
REIS = "https://rezepte.example.com/coconut-rice"
GARAM_MASALA = "re-010003 „Garam Masala“, rezepte/re-010003-garam-masala.md"


class GrundrezeptTest(unittest.TestCase):

    def setUp(self):
        self.wurzel = rezeptsammlung(self)
        self.schreibe_garam_masala("12")

    def schreibe_garam_masala(self, seite: str):
        schreibe(self.wurzel / "rezepte" / "re-010003-garam-masala.md", REZEPT_BUCH
                 .replace("kennung: re-010001", "kennung: re-010003")
                 .replace("titel: Kichererbsencurry", "titel: Garam Masala")
                 .replace("seite: 112", f"seite: {seite}"))

    def suche(self, titel: str, **angaben: str):
        """Die Zeilen, die das Skript zu diesem Verweis ausgibt."""
        lauf = self.rufe_auf(titel, **angaben)
        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        return lauf.stdout.splitlines()

    def rufe_auf(self, titel: str, **angaben: str):
        return fuehre_aus("grundrezept.py", "suchen", "--titel", titel,
                          *(teil for name, wert in angaben.items() for teil in (f"--{name}", wert)),
                          "--wurzel", self.wurzel)


class Erfasst(GrundrezeptTest):

    def test_auf_der_genannten_seite(self):
        for titel, seite in (("Garam Masala", "12"), ("garam masala", "12-13")):
            with self.subTest(f"{titel}, {seite}"):
                self.assertEqual(self.suche(titel, quelle=BUCH, seite=seite),
                                 [f"Grundrezept: {GARAM_MASALA}, Seite 12"])

    def test_ohne_seite_am_titel(self):
        self.assertEqual(self.suche("Garam Masala", quelle=BUCH),
                         [f"Grundrezept: {GARAM_MASALA}, Seite 12"])

    def test_an_der_adresse_auch_mit_anderem_titel(self):
        # Der Link sagt, welches Rezept gemeint ist, sein Text oft nur „my rice“.
        self.assertEqual(self.suche("my rice", adresse=f"{REIS}/?utm_source=x#top"), [
            "Grundrezept: re-010002 „Coconut Rice“, rezepte/re-010002-coconut-rice.md, "
            f"{REIS}"])

    def test_ein_eigenes(self):
        self.assertEqual(self.suche("Omas Pfannkuchen", quelle="eigen"), [
            "Grundrezept: re-020001 „Omas Pfannkuchen“, rezepte/re-020001-omas-pfannkuchen.md"])


class Unsicher(GrundrezeptTest):
    """Hier entscheidet, wer beide Texte liest."""

    def test_anderer_titel_auf_der_genannten_seite(self):
        self.assertEqual(self.suche("Gewürzmischung", quelle=BUCH, seite="12"), [
            f"Vielleicht: {GARAM_MASALA}, Seite 12",
            "Kandidat: „Gewürzmischung“, qu-010001 „Erfundenes Currybuch“, Seite 12"])

    def test_gleicher_titel_auf_einer_anderen_seite(self):
        self.assertEqual(self.suche("Garam Masala", quelle=BUCH, seite="14"), [
            f"Vielleicht: {GARAM_MASALA}, Seite 12",
            "Kandidat: „Garam Masala“, qu-010001 „Erfundenes Currybuch“, Seite 14"])

    def test_gleicher_titel_unter_einer_anderen_adresse_derselben_webseite(self):
        andere = "https://www.rezepte.example.com/rice-2"
        self.assertEqual(self.suche("Coconut Rice", adresse=andere), [
            f"Vielleicht: re-010002 „Coconut Rice“, rezepte/re-010002-coconut-rice.md, {REIS}",
            f"Kandidat: „Coconut Rice“, {andere}"])

    def test_ein_titel_der_im_anderen_steckt(self):
        # Der Verweis nennt das Grundrezept selten genau so, wie es heißt.
        schreibe(self.wurzel / "rezepte" / "re-020002-pizzateig.md", REZEPT_EIGEN
                 .replace("re-020001", "re-020002")
                 .replace("titel: Omas Pfannkuchen", 'titel: "Omas \\"bester\\" Pizzateig"'))
        for titel, angaben, kennung in (
                ("Pizzateig", {"quelle": "eigen"}, "re-020002"),
                ("Omas Pfannkuchen vom Blech", {"quelle": "eigen"}, "re-020001"),
                ("Garam", {"quelle": BUCH, "seite": "14"}, "re-010003"),
                ("Rice", {"adresse": "https://rezepte.example.com/rice-2"}, "re-010002")):
            with self.subTest(titel):
                zeilen = self.suche(titel, **angaben)

                self.assertEqual(len(zeilen), 2, zeilen)
                self.assertTrue(zeilen[0].startswith(f"Vielleicht: {kennung} "), zeilen)
                self.assertTrue(zeilen[1].startswith("Kandidat: "), zeilen)

    def test_zwei_mit_dem_titel_und_keine_seite(self):
        schreibe(self.wurzel / "rezepte" / "re-020002-pfannkuchen.md",
                 REZEPT_EIGEN.replace("re-020001", "re-020002"))

        zeilen = self.suche("Omas Pfannkuchen", quelle="eigen")

        self.assertEqual([z.split(":")[0] for z in zeilen],
                         ["Vielleicht", "Vielleicht", "Kandidat"])


class Kandidat(GrundrezeptTest):

    def test_mit_quelle_und_seite(self):
        vorher = inhalt(self.wurzel)

        self.assertEqual(self.suche("Paneer", quelle=BUCH, seite="xii"), [
            "Kandidat: „Paneer“, qu-010001 „Erfundenes Currybuch“, Seite xii"])
        self.assertEqual(inhalt(self.wurzel), vorher)

    def test_ohne_seite_mit_adresse_oder_eigen(self):
        faelle = [
            ({"quelle": BUCH}, "qu-010001 „Erfundenes Currybuch“, ohne Seite"),
            ({"quelle": WEBSEITE}, "qu-010002 „Beispielrezepte“, ohne Adresse"),
            ({"adresse": "https://andere.example.org/paneer?utm_source=x"},
             "https://andere.example.org/paneer"),
            ({"quelle": "eigen"}, "eigenes Rezept"),
        ]
        for angaben, fundstelle in faelle:
            with self.subTest(angaben):
                self.assertEqual(self.suche("Paneer", **angaben), [f"Kandidat: „Paneer“, {fundstelle}"])

    def test_dasselbe_gericht_aus_einer_anderen_quelle_ist_nicht_gemeint(self):
        # Der Verweis meint das Rezept dieses Buchs.
        self.assertEqual(self.suche("Garam Masala", quelle="qu-020001", seite="12"), [
            "Kandidat: „Garam Masala“, qu-020001 „Erfundenes Workbook“, Seite 12"])


class Ablehnen(GrundrezeptTest):

    def test_angaben_mit_denen_es_nie_etwas_faende(self):
        faelle = [
            ("Quelle gibt es nicht", "Paneer", {"quelle": "qu-019999", "seite": "12"}, "qu-019999"),
            ("Seite nicht vergleichbar", "Paneer", {"quelle": BUCH, "seite": "12f"}, "112-113"),
            ("Seite bei einer Webseite", "Paneer", {"quelle": WEBSEITE, "seite": "12"}, "--seite"),
            ("Seite bei eigen", "Paneer", {"quelle": "eigen", "seite": "12"}, "--seite"),
            ("Seite zur Adresse", "Paneer", {"adresse": REIS, "seite": "12"}, "--seite"),
            ("relativer Link", "Paneer", {"adresse": "/paneer"}, "https://"),
            ("leerer Titel", " ", {"quelle": BUCH}, "--titel"),
        ]
        for fall, titel, angaben, grund in faelle:
            with self.subTest(fall):
                lauf = self.rufe_auf(titel, **angaben)

                self.assertEqual(lauf.returncode, 2, lauf.stdout)
                self.assertIn(grund, lauf.stderr)

    def test_eine_neuere_formatversion(self):
        self.wurzel = rezeptsammlung(self, marker=dict(SAMMLUNG, formatversion=FORMATVERSION + 1))

        lauf = self.rufe_auf("Paneer", quelle=BUCH)

        self.assertEqual(lauf.returncode, 2, lauf.stdout)
        self.assertIn("Plugin aktualisieren", lauf.stderr)


if __name__ == "__main__":
    unittest.main()
