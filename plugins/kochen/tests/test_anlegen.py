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
                          "--name", "Haushalt Beispiel",
                          "--person", "Anna=anna@example.com", "--person", "Ben")

        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        marker = json.loads((wurzel / HAUSHALT_MARKER).read_text(encoding="utf-8"))
        self.assertEqual(marker["formatversion"], FORMATVERSION)
        self.assertEqual(marker["name"], "Haushalt Beispiel")
        self.assertEqual(marker["personen"], [
            {"name": "Anna", "konto": "anna@example.com"},
            {"name": "Ben", "konto": None},
        ])
        # An jedem Tag lässt sich jede Mahlzeit planen; Wochentage gibt es nicht.
        self.assertEqual(marker["mahlzeiten"], [
            {"kennung": "fruehstueck", "name": "Frühstück", "personen": 2},
            {"kennung": "mittag", "name": "Mittagessen", "personen": 2},
            {"kennung": "abend", "name": "Abendessen", "personen": 2},
        ])
        self.assertIn("Salz", marker["grundvorrat"])
        for ordner in ("speiseplan", "kochprotokoll"):
            self.assertTrue((wurzel / ordner).is_dir(), ordner)

    def test_ohne_person_oder_mit_doppelter_person_schreibt_es_nichts(self):
        for name, personen in (("ohne Person", []),
                               ("Name doppelt", ["--person", "Anna", "--person", "Anna=a@b.de"]),
                               ("Konto doppelt", ["--person", "Anna=a@b.de",
                                                  "--person", "Ben=a@b.de"])):
            with self.subTest(name):
                ordner = leerer_ordner(self)

                lauf = fuehre_aus("anlegen.py", "haushalt", "--wurzel", ordner / "Haushalt",
                                  *personen)

                self.assertNotEqual(lauf.returncode, 0)
                self.assertEqual(list(ordner.iterdir()), [])
                self.assertIn("--person", lauf.stderr)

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

    def test_schreibt_nichts_wenn_die_formatversion_nicht_lesbar_ist(self):
        for name, marker in (("als Text", {"formatversion": "2"}), ("fehlt", {}),
                             ("kein JSON", None)):
            with self.subTest(name):
                wurzel = leerer_ordner(self) / "Rezeptsammlung"
                wurzel.mkdir()
                (wurzel / SAMMLUNG_MARKER).write_text(
                    "{ kaputt" if marker is None else json.dumps(marker), encoding="utf-8")

                lauf = fuehre_aus("anlegen.py", "rezeptsammlung", "--wurzel", wurzel)

                self.assertNotEqual(lauf.returncode, 0)
                self.assertEqual([p.name for p in wurzel.iterdir()], [SAMMLUNG_MARKER])


class GetrennteDatenorte(unittest.TestCase):

    def test_legt_keine_rezeptsammlung_in_einem_haushalt_an_und_umgekehrt(self):
        for art, fremder_marker, mehr in (("rezeptsammlung", HAUSHALT_MARKER, []),
                                          ("haushalt", SAMMLUNG_MARKER, ["--person", "Anna"])):
            with self.subTest(art):
                wurzel = leerer_ordner(self) / "Ordner"
                wurzel.mkdir()
                (wurzel / fremder_marker).write_text(
                    json.dumps({"formatversion": FORMATVERSION}), encoding="utf-8")

                lauf = fuehre_aus("anlegen.py", art, "--wurzel", wurzel, *mehr)

                self.assertNotEqual(lauf.returncode, 0)
                self.assertEqual([p.name for p in wurzel.iterdir()], [fremder_marker])
                self.assertIn(fremder_marker, lauf.stderr)


if __name__ == "__main__":
    unittest.main()
