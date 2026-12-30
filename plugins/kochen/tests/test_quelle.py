"""Prüft `quelle.py` gegen künstliche Rezeptsammlungen.

    <python> -m unittest discover -s plugins/kochen/tests

Die Rezeptsammlung aus `arbeitsordner.py` führt ein Buch, „Erfundenes
Currybuch“ von Erna Beispiel, mit einem Rezept auf Seite 112.
"""

from __future__ import annotations

import unittest
from pathlib import Path

from arbeitsordner import (
    FORMATVERSION, QUELLE_BUCH, REZEPT_BUCH, SAMMLUNG, fuehre_aus, inhalt, rezeptsammlung,
    schreibe,
)

TITEL = "Erfundenes Currybuch"
AUTOR = "Erna Beispiel"
ISBN = "9783161484100"
GEFUNDEN = "Quelle: qu-010001, quellen/qu-010001-erfundenes-currybuch.md"


class BuchTest(unittest.TestCase):

    def setUp(self):
        self.wurzel = rezeptsammlung(self)

    def suche(self, titel: str = TITEL, autor: str = AUTOR, isbn: str | None = None,
              seite: str = "20", wurzel: Path | None = None):
        return fuehre_aus("quelle.py", "buch", "--titel", titel, "--autor", autor,
                          *(["--isbn", isbn] if isbn else []), "--seite", seite,
                          "--wurzel", wurzel or self.wurzel)

    def buch_ohne_isbn(self):
        schreibe(self.wurzel / "quellen" / "qu-010001-erfundenes-currybuch.md",
                 QUELLE_BUCH.replace(f'isbn: "{ISBN}"\n', ""))


class BuchErkennen(BuchTest):

    def test_an_der_isbn_auch_mit_anderem_titel(self):
        # Mit und ohne Striche, und als ISBN-10, wie sie in älteren Büchern steht.
        for isbn in (ISBN, "978-3-16-148410-0", "3-16-148410-X"):
            with self.subTest(isbn):
                lauf = self.suche(titel="Currybuch", autor="E. Beispiel", isbn=isbn)

                self.assertEqual(lauf.returncode, 0, lauf.stderr)
                self.assertIn(GEFUNDEN, lauf.stdout.splitlines())

    def test_ohne_isbn_an_titel_und_autor(self):
        for titel, autor in ((TITEL, AUTOR), ("ERFUNDENES  Currybuch!", "Beispiel, Erna"),
                             (TITEL, "Erna Beispiel und Otto Muster")):
            with self.subTest(f"{titel}, {autor}"):
                lauf = self.suche(titel, autor)

                self.assertEqual(lauf.returncode, 0, lauf.stderr)
                self.assertIn(GEFUNDEN, lauf.stdout.splitlines())

    def test_an_titel_und_autor_wenn_die_quelle_keine_isbn_hat(self):
        self.buch_ohne_isbn()

        lauf = self.suche(isbn=ISBN)

        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        self.assertIn(GEFUNDEN, lauf.stdout.splitlines())

    def test_ein_anderes_buch_ist_noch_keine_quelle(self):
        faelle = [
            ("anderer Titel", "Erfundenes Suppenbuch", AUTOR, None),
            ("anderer Autor", TITEL, "Otto Muster", None),
            # Eine andere Ausgabe hat andere Seiten.
            ("andere ISBN", TITEL, AUTOR, "9780306406157"),
        ]
        for fall, titel, autor, isbn in faelle:
            with self.subTest(fall):
                lauf = self.suche(titel, autor, isbn, seite="112")

                self.assertEqual(lauf.returncode, 0, lauf.stderr)
                self.assertIn("Quelle: noch keine", lauf.stdout.splitlines())
                self.assertNotIn(GEFUNDEN, lauf.stdout)


class SeiteSchonErfasst(BuchTest):

    def test_dieselbe_seite_bricht_mit_verweis_auf_das_rezept_ab(self):
        vorher = inhalt(self.wurzel)

        lauf = self.suche(seite="112")

        self.assertEqual(lauf.returncode, 1, lauf.stdout + lauf.stderr)
        self.assertIn("re-010001", lauf.stderr)
        self.assertIn("Kichererbsencurry", lauf.stderr)
        self.assertIn("rezepte/re-010001-kichererbsencurry.md", lauf.stderr)
        self.assertEqual(inhalt(self.wurzel), vorher)

    def test_jede_gemeinsame_seite_zaehlt(self):
        # Wer nur die zweite Seite fotografiert, hat dasselbe Rezept vor sich.
        faelle = [
            ('"112-113"', "113", True),
            ('"112-113"', "113-114", True),
            ('"112–114"', "113", True),
            ("112", "111-113", True),
            ('"112-113"', "114", False),
            ("112", "12", False),
            ("xii", "XII", True),
            ("xii", "xi-xii", True),
            ("xii", "12", False),
            ('"S. 112"', "112", True),
            ('"112, 115"', "115", True),
            ('"Einleger A"', "Einleger B", False),
        ]
        for erfasst, gesucht, doppelt in faelle:
            with self.subTest(f"erfasst {erfasst}, gesucht {gesucht}"):
                schreibe(self.wurzel / "rezepte" / "re-010001-kichererbsencurry.md",
                         REZEPT_BUCH.replace("seite: 112", f"seite: {erfasst}"))

                lauf = self.suche(seite=gesucht)

                self.assertEqual(lauf.returncode, 1 if doppelt else 0, lauf.stdout + lauf.stderr)

    def test_nennt_jedes_rezept_auf_der_seite(self):
        schreibe(self.wurzel / "rezepte" / "re-020002-raita.md",
                 REZEPT_BUCH.replace("re-010001", "re-020002").replace('"01"', '"02"')
                 .replace("titel: Kichererbsencurry", "titel: Raita"))

        lauf = self.suche(seite="112")

        self.assertEqual(lauf.returncode, 1)
        self.assertIn("Kichererbsencurry", lauf.stderr)
        self.assertIn("Raita", lauf.stderr)


class Ablehnen(BuchTest):

    def test_eine_isbn_mit_falscher_pruefziffer(self):
        # Meist eine falsch gelesene Ziffer. Verglichen würde sie nie passen.
        lauf = self.suche(isbn="9783161484101")

        self.assertEqual(lauf.returncode, 2, lauf.stdout)
        self.assertIn("9783161484101", lauf.stderr)
        self.assertIn("Prüfziffer", lauf.stderr)

    def test_eine_leere_angabe(self):
        for angabe in ({"titel": " "}, {"autor": "?"}, {"seite": ""}):
            with self.subTest(angabe):
                lauf = self.suche(**angabe)

                self.assertEqual(lauf.returncode, 2, lauf.stdout)
                self.assertIn(next(iter(angabe)), lauf.stderr)

    def test_eine_neuere_formatversion(self):
        neu = rezeptsammlung(self, marker=dict(SAMMLUNG, formatversion=FORMATVERSION + 1))

        lauf = self.suche(wurzel=neu)

        self.assertEqual(lauf.returncode, 2, lauf.stdout)
        self.assertIn("Plugin aktualisieren", lauf.stderr)


if __name__ == "__main__":
    unittest.main()
