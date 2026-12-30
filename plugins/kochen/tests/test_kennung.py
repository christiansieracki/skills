"""Prüft `kennung.py` gegen künstliche Rezeptsammlungen.

    <python> -m unittest discover -s plugins/kochen/tests

Die Rezeptsammlung aus `arbeitsordner.py` hat zwei Rezepte von Erfasser 01 und
eines von Erfasser 02.
"""

from __future__ import annotations

import copy
import unittest

from arbeitsordner import (
    FORMATVERSION, REZEPT_EIGEN, SAMMLUNG, fuehre_aus, inhalt, rezeptsammlung, schreibe,
)


class NaechsteKennung(unittest.TestCase):

    def test_jeder_erfasser_zaehlt_in_seinem_eigenen_bereich_weiter(self):
        wurzel = rezeptsammlung(self)

        for nummer, erwartet in (("01", "re-010003"), ("02", "re-020002")):
            with self.subTest(nummer):
                lauf = fuehre_aus("kennung.py", "rezept", "--erfasser", nummer,
                                  "--wurzel", wurzel)

                self.assertEqual(lauf.returncode, 0, lauf.stderr)
                # Nur die Kennung, damit der Skill die Ausgabe direkt nehmen kann.
                self.assertEqual(lauf.stdout, erwartet + "\n")

    def test_das_erste_rezept_eines_erfassers(self):
        wurzel = rezeptsammlung(self, mit_beispielen=False)

        lauf = fuehre_aus("kennung.py", "rezept", "--erfasser", "02", "--wurzel", wurzel)

        self.assertEqual(lauf.stdout, "re-020001\n", lauf.stderr)

    def test_eine_luecke_wird_nicht_wieder_vergeben(self):
        wurzel = rezeptsammlung(self)
        (wurzel / "rezepte" / "re-010001-kichererbsencurry.md").unlink()

        lauf = fuehre_aus("kennung.py", "rezept", "--erfasser", "01", "--wurzel", wurzel)

        self.assertEqual(lauf.stdout, "re-010003\n", lauf.stderr)

    def test_eine_kennung_auf_die_noch_ein_rezept_verweist_ist_nicht_frei(self):
        # Sonst zeigte der Verweis nach dem nächsten Import auf ein anderes
        # Gericht, und pruefen.py sähe es nicht.
        wurzel = rezeptsammlung(self)
        schreibe(wurzel / "rezepte" / "re-020001-omas-pfannkuchen.md", REZEPT_EIGEN.replace(
            "grundrezepte: []", "grundrezepte: [re-010002]"))
        (wurzel / "rezepte" / "re-010002-coconut-rice.md").unlink()

        lauf = fuehre_aus("kennung.py", "rezept", "--erfasser", "01", "--wurzel", wurzel)

        self.assertEqual(lauf.stdout, "re-010003\n", lauf.stderr)

    def test_zaehlt_eine_kennung_die_nur_im_frontmatter_steht(self):
        # Umbenannt, und das Frontmatter ist an anderer Stelle kaputt: Die
        # Kennung ist trotzdem vergeben.
        wurzel = rezeptsammlung(self)
        text = REZEPT_EIGEN.replace("re-020001", "re-020007").replace(
            "titel: Omas Pfannkuchen", "titel: Omas: Pfannkuchen")
        schreibe(wurzel / "rezepte" / "pfannkuchen.md", text)

        lauf = fuehre_aus("kennung.py", "rezept", "--erfasser", "02", "--wurzel", wurzel)

        self.assertEqual(lauf.stdout, "re-020008\n", lauf.stderr)

    def test_eine_kennung_an_einem_bild_oder_einer_sicherung_ist_nicht_frei(self):
        # Ein Import, der nach dem Sichern der Webseite abbrach: Das nächste
        # Rezept bekäme sonst dessen Dateien untergeschoben.
        for datei in ("sicherungen/re-010003.html", "bilder/re-010003-1.jpg"):
            with self.subTest(datei):
                wurzel = rezeptsammlung(self)
                schreibe(wurzel / datei, "x")

                lauf = fuehre_aus("kennung.py", "rezept", "--erfasser", "01",
                                  "--wurzel", wurzel)

                self.assertEqual(lauf.stdout, "re-010004\n", lauf.stderr)

    def test_quellen_zaehlen_getrennt_von_rezepten(self):
        wurzel = rezeptsammlung(self)

        for nummer, erwartet in (("01", "qu-010003"), ("02", "qu-020002")):
            with self.subTest(nummer):
                lauf = fuehre_aus("kennung.py", "quelle", "--erfasser", nummer,
                                  "--wurzel", wurzel)

                self.assertEqual(lauf.returncode, 0, lauf.stderr)
                self.assertEqual(lauf.stdout, erwartet + "\n")

    def test_eine_quelle_auf_die_noch_ein_rezept_verweist_ist_nicht_frei(self):
        wurzel = rezeptsammlung(self)
        (wurzel / "quellen" / "qu-010002-beispielrezepte.md").unlink()

        lauf = fuehre_aus("kennung.py", "quelle", "--erfasser", "01", "--wurzel", wurzel)

        self.assertEqual(lauf.stdout, "qu-010003\n", lauf.stderr)

    def test_gibt_keine_kennung_aus_die_es_nicht_geben_darf(self):
        doppelt = copy.deepcopy(SAMMLUNG)
        doppelt["erfasser"][1]["nummer"] = "01"
        faelle = [
            ("unbekannter Erfasser", SAMMLUNG, "03", "01 Erfasserin Eins, 02 Erfasser Zwei"),
            ("zwei Erfasser mit derselben Nummer", doppelt, "01", "erfasser[2].nummer:"),
            ("neuere Formatversion", dict(SAMMLUNG, formatversion=FORMATVERSION + 1), "01",
             "Plugin aktualisieren"),
        ]
        for fall, marker, nummer, meldung in faelle:
            with self.subTest(fall):
                wurzel = rezeptsammlung(self, marker=marker)
                vorher = inhalt(wurzel)

                lauf = fuehre_aus("kennung.py", "rezept", "--erfasser", nummer,
                                  "--wurzel", wurzel)

                self.assertEqual(lauf.returncode, 2, lauf.stdout + lauf.stderr)
                self.assertEqual(lauf.stdout, "")
                self.assertIn(meldung, lauf.stderr)
                self.assertEqual(inhalt(wurzel), vorher)

    def test_der_bereich_eines_erfassers_ist_voll(self):
        wurzel = rezeptsammlung(self)
        schreibe(wurzel / "rezepte" / "re-019999.md", REZEPT_EIGEN)

        lauf = fuehre_aus("kennung.py", "rezept", "--erfasser", "01", "--wurzel", wurzel)

        self.assertEqual(lauf.returncode, 2, lauf.stdout + lauf.stderr)
        self.assertEqual(lauf.stdout, "")
        self.assertIn("9999", lauf.stderr)


if __name__ == "__main__":
    unittest.main()
