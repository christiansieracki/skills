"""Prüft `anlegen.py` gegen leere Ordner im Temp-Verzeichnis.

    <python> -m unittest discover -s plugins/kochen/tests

Geprüft wird, was auf der Platte entsteht und was auf der Konsole steht: das
ist, was ein Erfasser und ein Skill zu sehen bekommen.
"""

from __future__ import annotations

import json
import unittest

from arbeitsordner import (
    FORMATVERSION, SAMMLUNG_MARKER, fuehre_aus, leerer_ordner,
)


class RezeptsammlungAnlegen(unittest.TestCase):

    def test_legt_markerdatei_mit_formatversion_und_startstruktur_an(self):
        wurzel = leerer_ordner(self) / "Rezeptsammlung"

        lauf = fuehre_aus("anlegen.py", "rezeptsammlung", "--wurzel", wurzel)

        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        marker = json.loads((wurzel / SAMMLUNG_MARKER).read_text(encoding="utf-8"))
        self.assertEqual(marker["formatversion"], FORMATVERSION)
        self.assertEqual(marker["erfasser"], [])
        # Kein index/ und kein vormerkungen/: beides liegt im Serverteil (ADR 0004).
        self.assertEqual(sorted(p.name for p in wurzel.iterdir()),
                         ["README.md", "bilder", "quellen", "rezepte",
                          SAMMLUNG_MARKER, "sicherungen"])

    def test_ueberschreibt_beim_zweiten_lauf_nichts(self):
        wurzel = leerer_ordner(self) / "Rezeptsammlung"
        fuehre_aus("anlegen.py", "rezeptsammlung", "--wurzel", wurzel)
        marker = wurzel / SAMMLUNG_MARKER
        marker.write_text(marker.read_text(encoding="utf-8").replace(
            '"erfasser": []', '"erfasser": [{"name": "Erna", "nummer": "01"}]'),
            encoding="utf-8")
        (wurzel / "bilder").rmdir()

        lauf = fuehre_aus("anlegen.py", "rezeptsammlung", "--wurzel", wurzel)

        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        self.assertIn("Erna", marker.read_text(encoding="utf-8"))
        self.assertTrue((wurzel / "bilder").is_dir())
        self.assertIn("war schon da  rezeptsammlung.json", lauf.stdout)

    def test_findet_die_wurzel_ohne_angabe_an_der_markerdatei(self):
        wurzel = leerer_ordner(self) / "Rezeptsammlung"
        fuehre_aus("anlegen.py", "rezeptsammlung", "--wurzel", wurzel)
        (wurzel / "quellen").rmdir()

        lauf = fuehre_aus("anlegen.py", "rezeptsammlung", cwd=wurzel / "rezepte")

        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        self.assertTrue((wurzel / "quellen").is_dir())
        self.assertFalse((wurzel / "rezepte" / SAMMLUNG_MARKER).exists())


class NeuereFormatversion(unittest.TestCase):

    def test_schreibt_nichts_und_sagt_dass_das_plugin_zu_alt_ist(self):
        wurzel = leerer_ordner(self) / "Rezeptsammlung"
        wurzel.mkdir()
        (wurzel / SAMMLUNG_MARKER).write_text(
            json.dumps({"formatversion": FORMATVERSION + 1}), encoding="utf-8")

        lauf = fuehre_aus("anlegen.py", "rezeptsammlung", "--wurzel", wurzel)

        self.assertNotEqual(lauf.returncode, 0)
        self.assertEqual([p.name for p in wurzel.iterdir()], [SAMMLUNG_MARKER])
        self.assertIn(f"Formatversion {FORMATVERSION + 1}", lauf.stderr)
        self.assertIn("Plugin aktualisieren", lauf.stderr)
        self.assertIn("/plugin update kochen@christiansieracki-skills", lauf.stderr)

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


if __name__ == "__main__":
    unittest.main()
