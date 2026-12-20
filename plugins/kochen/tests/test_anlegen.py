"""Prüft `anlegen.py` gegen leere Ordner im Temp-Verzeichnis.

    <python> -m unittest discover -s plugins/kochen/tests

Geprüft wird, was auf der Platte entsteht und was auf der Konsole steht: das
ist, was ein Erfasser und ein Skill zu sehen bekommen.
"""

from __future__ import annotations

import json
import unittest

from arbeitsordner import (
    FORMATVERSION, HAUSHALT_MARKER, SAMMLUNG_MARKER, fuehre_aus, leerer_ordner,
)


class RezeptsammlungAnlegen(unittest.TestCase):

    def test_legt_markerdatei_mit_formatversion_und_startstruktur_an(self):
        wurzel = leerer_ordner(self) / "Rezeptsammlung"

        lauf = fuehre_aus("anlegen.py", "rezeptsammlung", "--wurzel", wurzel)

        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        marker = json.loads((wurzel / SAMMLUNG_MARKER).read_text(encoding="utf-8"))
        self.assertEqual(marker["formatversion"], FORMATVERSION)
        self.assertEqual(marker["erfasser"], [])
        for ordner in ("rezepte", "quellen", "bilder", "sicherungen", "index",
                       "vormerkungen"):
            self.assertTrue((wurzel / ordner).is_dir(), ordner)
        self.assertTrue((wurzel / "README.md").is_file())

    def test_ueberschreibt_beim_zweiten_lauf_nichts(self):
        wurzel = leerer_ordner(self) / "Rezeptsammlung"
        fuehre_aus("anlegen.py", "rezeptsammlung", "--wurzel", wurzel)
        marker = wurzel / SAMMLUNG_MARKER
        marker.write_text(marker.read_text(encoding="utf-8").replace(
            '"erfasser": []', '"erfasser": [{"name": "Erna", "nummer": "01"}]'),
            encoding="utf-8")
        (wurzel / "index").rmdir()

        lauf = fuehre_aus("anlegen.py", "rezeptsammlung", "--wurzel", wurzel)

        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        self.assertIn("Erna", marker.read_text(encoding="utf-8"))
        self.assertTrue((wurzel / "index").is_dir())
        self.assertIn("war schon da  rezeptsammlung.json", lauf.stdout)

    def test_findet_die_wurzel_ohne_angabe_an_der_markerdatei(self):
        wurzel = leerer_ordner(self) / "Rezeptsammlung"
        fuehre_aus("anlegen.py", "rezeptsammlung", "--wurzel", wurzel)
        (wurzel / "quellen").rmdir()

        lauf = fuehre_aus("anlegen.py", "rezeptsammlung", cwd=wurzel / "rezepte")

        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        self.assertTrue((wurzel / "quellen").is_dir())
        self.assertFalse((wurzel / "rezepte" / SAMMLUNG_MARKER).exists())


class HaushaltAnlegen(unittest.TestCase):

    def test_fuehrt_personen_mit_und_ohne_konto_mahlzeiten_und_grundvorrat(self):
        wurzel = leerer_ordner(self) / "Haushalt"

        lauf = fuehre_aus("anlegen.py", "haushalt", "--wurzel", wurzel,
                          "--name", "Familie Beispiel",
                          "--person", "Anna=anna@example.com", "--person", "Ben")

        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        marker = json.loads((wurzel / HAUSHALT_MARKER).read_text(encoding="utf-8"))
        self.assertEqual(marker["formatversion"], FORMATVERSION)
        self.assertEqual(marker["name"], "Familie Beispiel")
        self.assertEqual(marker["personen"], [
            {"name": "Anna", "konto": "anna@example.com"},
            {"name": "Ben", "konto": None},
        ])
        self.assertEqual(marker["mahlzeiten"], [
            {"kennung": "abend", "name": "Abendessen", "personen": 2,
             "tage": ["mo", "di", "mi", "do", "fr", "sa", "so"]},
        ])
        self.assertIn("Salz", marker["grundvorrat"])
        for ordner in ("speiseplan", "kochprotokoll"):
            self.assertTrue((wurzel / ordner).is_dir(), ordner)

    def test_der_angelegte_haushalt_besteht_die_pruefung(self):
        wurzel = leerer_ordner(self) / "Haushalt"
        fuehre_aus("anlegen.py", "haushalt", "--wurzel", wurzel, "--person", "Anna")

        lauf = fuehre_aus("pruefen.py", "--wurzel", wurzel)

        self.assertEqual(lauf.returncode, 0, lauf.stdout + lauf.stderr)


class NeuereFormatversion(unittest.TestCase):

    def test_schreibt_nichts_und_sagt_dass_das_plugin_zu_alt_ist(self):
        for art, marker_name in (("rezeptsammlung", SAMMLUNG_MARKER),
                                 ("haushalt", HAUSHALT_MARKER)):
            with self.subTest(art=art):
                wurzel = leerer_ordner(self) / art
                wurzel.mkdir()
                (wurzel / marker_name).write_text(
                    json.dumps({"formatversion": FORMATVERSION + 1}), encoding="utf-8")
                vorher = sorted(p.name for p in wurzel.iterdir())

                lauf = fuehre_aus("anlegen.py", art, "--wurzel", wurzel)

                self.assertNotEqual(lauf.returncode, 0)
                self.assertEqual(sorted(p.name for p in wurzel.iterdir()), vorher)
                self.assertIn(f"Formatversion {FORMATVERSION + 1}", lauf.stderr)
                self.assertIn("Plugin aktualisieren", lauf.stderr)
                self.assertIn("/plugin update kochen@christiansieracki-skills",
                              lauf.stderr)


if __name__ == "__main__":
    unittest.main()
