"""Prüft `erfasser.py` gegen künstliche Rezeptsammlungen.

    <python> -m unittest discover -s plugins/kochen/tests

Geprüft wird, was danach in der Markerdatei steht. Wird ein Erfasser
abgelehnt, darf sich an der ganzen Rezeptsammlung nichts geändert haben.
"""

from __future__ import annotations

import json
import unittest

from arbeitsordner import (
    FORMATVERSION, SAMMLUNG, SAMMLUNG_MARKER, fuehre_aus, inhalt, rezeptsammlung,
)


def eingetragene(wurzel) -> list[dict]:
    return json.loads((wurzel / SAMMLUNG_MARKER).read_text(encoding="utf-8"))["erfasser"]


class ErfasserEintragen(unittest.TestCase):

    def test_ein_neuer_erfasser_steht_mit_name_und_nummer_in_der_markerdatei(self):
        wurzel = rezeptsammlung(self)

        lauf = fuehre_aus("erfasser.py", "eintragen", "--name", "Jörg", "--nummer", "03",
                          "--wurzel", wurzel)

        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        self.assertEqual(eingetragene(wurzel), [
            {"name": "Erfasserin Eins", "nummer": "01"},
            {"name": "Erfasser Zwei", "nummer": "02"},
            {"name": "Jörg", "nummer": "03"},
        ])
        pruefung = fuehre_aus("pruefen.py", "--wurzel", wurzel)
        self.assertEqual(pruefung.returncode, 0, pruefung.stdout + pruefung.stderr)

    def test_lehnt_ab_was_die_markerdatei_verletzen_wuerde(self):
        faelle = [
            ("nummer doppelt", "Jörg", "01", "nummer"),
            ("name doppelt", "Erfasser Zwei", "03", "name"),
            ("name doppelt bis auf Leerzeichen", " Erfasser Zwei ", "03", "name"),
            ("nummer einstellig", "Jörg", "3", "nummer"),
            ("name leer", " ", "03", "name"),
        ]
        wurzel = rezeptsammlung(self)
        vorher = inhalt(wurzel)
        for fall, name, nummer, feld in faelle:
            with self.subTest(fall):
                lauf = fuehre_aus("erfasser.py", "eintragen", "--name", name,
                                  "--nummer", nummer, "--wurzel", wurzel)

                self.assertEqual(lauf.returncode, 2, lauf.stdout + lauf.stderr)
                self.assertIn(f"erfasser[3].{feld}:", lauf.stderr)
                # Damit der Erfasser sieht, was noch frei ist.
                self.assertIn("01 Erfasserin Eins", lauf.stderr)
                self.assertIn("02 Erfasser Zwei", lauf.stderr)
                self.assertEqual(inhalt(wurzel), vorher)

    def test_schreibt_nichts_in_eine_markerdatei_die_es_nicht_versteht(self):
        faelle = [
            ("neuere Formatversion", dict(SAMMLUNG, formatversion=FORMATVERSION + 1),
             "Plugin aktualisieren"),
            ("erfasser fehlt", {"formatversion": FORMATVERSION, "name": "Testsammlung"},
             "erfasser: fehlt"),
        ]
        for fall, marker, meldung in faelle:
            with self.subTest(fall):
                wurzel = rezeptsammlung(self, marker=marker, mit_beispielen=False)
                vorher = inhalt(wurzel)

                lauf = fuehre_aus("erfasser.py", "eintragen", "--name", "Jörg",
                                  "--nummer", "03", "--wurzel", wurzel)

                self.assertEqual(lauf.returncode, 2, lauf.stdout + lauf.stderr)
                self.assertIn(meldung, lauf.stderr)
                self.assertEqual(inhalt(wurzel), vorher)


if __name__ == "__main__":
    unittest.main()
