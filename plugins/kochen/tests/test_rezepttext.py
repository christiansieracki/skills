"""Prüft `rezepttext.py` und was danach an einem Rezept noch korrigiert werden darf.

    <python> -m unittest discover -s plugins/kochen/tests
"""

from __future__ import annotations

import unittest

from arbeitsordner import (
    FORMATVERSION, REZEPT_EIGEN, SAMMLUNG, fuehre_aus, inhalt, rezeptsammlung, schreibe,
    verstoesse,
)

# Das Rezept von Erfasser 02.
EIGEN = "rezepte/re-020001-omas-pfannkuchen.md"
SUMME = 'pruefsumme: "1089a2a815947715"\n'
OHNE_SUMME = REZEPT_EIGEN.replace(SUMME, "")


class RezepttextTest(unittest.TestCase):

    def setUp(self):
        self.wurzel = rezeptsammlung(self)

    def halte_fest(self, datei: str = EIGEN):
        return fuehre_aus("rezepttext.py", "festhalten", datei, "--wurzel", self.wurzel)

    def pruefe(self):
        return fuehre_aus("pruefen.py", "--wurzel", self.wurzel)

    def rezept(self) -> str:
        return (self.wurzel / EIGEN).read_text(encoding="utf-8")


class Festhalten(RezepttextTest):

    def test_ein_neues_rezept_besteht_danach_die_pruefung(self):
        schreibe(self.wurzel / EIGEN, OHNE_SUMME)

        lauf = self.halte_fest()

        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        self.assertIn(SUMME, self.rezept())
        self.assertEqual(self.rezept().replace(SUMME, ""), OHNE_SUMME)
        geprueft = self.pruefe()
        self.assertEqual(geprueft.returncode, 0, geprueft.stdout)

    def test_ein_leeres_feld_wird_ausgefuellt(self):
        schreibe(self.wurzel / EIGEN, REZEPT_EIGEN.replace(SUMME, "pruefsumme:\n"))

        lauf = self.halte_fest()

        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        geprueft = self.pruefe()
        self.assertEqual(geprueft.returncode, 0, geprueft.stdout)

    def test_ein_strich_im_rezepttext_ist_nicht_das_ende_des_frontmatters(self):
        text = OHNE_SUMME + "\n---\n\nSchmeckt auch kalt.\n"
        schreibe(self.wurzel / EIGEN, text)

        self.assertEqual(self.halte_fest().returncode, 0)

        self.assertEqual(self.rezept().split("---\n")[2:], text.split("---\n")[2:])
        self.assertEqual(self.pruefe().returncode, 0)

    def test_andere_zeilenenden_sind_derselbe_text_und_bleiben_stehen(self):
        vorher = OHNE_SUMME.replace("\n", "\r\n").encode("utf-8")
        (self.wurzel / EIGEN).write_bytes(vorher)

        lauf = self.halte_fest()

        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        zeile = SUMME.replace("\n", "\r\n").encode("utf-8")
        nachher = (self.wurzel / EIGEN).read_bytes()
        self.assertIn(zeile, nachher)
        self.assertEqual(nachher.replace(zeile, b""), vorher)
        self.assertEqual(self.pruefe().returncode, 0)

    def test_ein_zweites_mal_aendert_nichts(self):
        vorher = inhalt(self.wurzel)

        lauf = self.halte_fest()

        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        self.assertEqual(inhalt(self.wurzel), vorher)

    def test_einen_geaenderten_rezepttext_haelt_es_nicht_neu_fest(self):
        # Sonst wäre die Änderung danach nicht mehr zu erkennen.
        schreibe(self.wurzel / EIGEN, REZEPT_EIGEN.replace("Pfanne", "Form"))
        vorher = inhalt(self.wurzel)

        lauf = self.halte_fest()

        self.assertEqual(lauf.returncode, 2, lauf.stdout)
        self.assertIn("geändert", lauf.stderr)
        self.assertEqual(inhalt(self.wurzel), vorher)

    def test_schreibt_nichts_wenn_es_nicht_geht(self):
        ohne_text = OHNE_SUMME.replace("Alles verrühren und in der Pfanne ausbacken.\n", "")
        faelle = [
            ("kein Rezepttext", EIGEN, ohne_text, "Rezepttext"),
            ("Frontmatter nicht lesbar", EIGEN, OHNE_SUMME.replace("---\nkennung", "kennung"),
             "Frontmatter"),
            ("Datei fehlt", "rezepte/weg.md", OHNE_SUMME, "rezepte/weg.md"),
            ("kein Rezept", "quellen/qu-010001-erfundenes-currybuch.md", OHNE_SUMME, "rezepte/"),
        ]
        for fall, datei, text, grund in faelle:
            with self.subTest(fall):
                schreibe(self.wurzel / EIGEN, text)
                vorher = inhalt(self.wurzel)

                lauf = self.halte_fest(datei)

                self.assertEqual(lauf.returncode, 2, lauf.stdout)
                self.assertIn(grund, lauf.stderr)
                self.assertEqual(inhalt(self.wurzel), vorher)

    def test_eine_neuere_formatversion(self):
        self.wurzel = rezeptsammlung(self, marker=dict(SAMMLUNG, formatversion=FORMATVERSION + 1))
        schreibe(self.wurzel / EIGEN, OHNE_SUMME)

        lauf = self.halte_fest()

        self.assertEqual(lauf.returncode, 2, lauf.stdout)
        self.assertIn("Plugin aktualisieren", lauf.stderr)
        self.assertEqual(self.rezept(), OHNE_SUMME)


class Korrigieren(RezepttextTest):
    """Erfasser 01 korrigiert das Rezept von Erfasser 02."""

    def test_die_erschliessung_eines_fremden_rezepts(self):
        schreibe(self.wurzel / EIGEN, REZEPT_EIGEN
                 .replace("zeit_gesamt: 30", "zeit_gesamt: 40\nzeit_aktiv: 25")
                 .replace("menge: 250", "menge: 300")
                 .replace("grundrezepte: []", "grundrezepte: [re-010001]"))

        lauf = self.pruefe()

        self.assertEqual(lauf.returncode, 0, lauf.stdout)
        self.assertIn('erfasser: "02"', self.rezept())

    def test_ein_mitgeaenderter_rezepttext_faellt_auf(self):
        schreibe(self.wurzel / EIGEN, REZEPT_EIGEN
                 .replace("menge: 250", "menge: 300")
                 .replace("Alles verrühren", "300 g Mehl verrühren"))

        lauf = self.pruefe()

        self.assertEqual(lauf.returncode, 1, lauf.stdout)
        meldungen = verstoesse(lauf.stdout)
        self.assertEqual(len(meldungen), 1, meldungen)
        self.assertTrue(meldungen[0].startswith(f"{EIGEN}: Rezepttext:"), meldungen)


if __name__ == "__main__":
    unittest.main()
