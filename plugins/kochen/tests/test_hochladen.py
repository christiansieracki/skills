"""Prüft an `hochladen.py schreiben`, in welcher Form Rezepte, Quellen und Bilder in die App gehen.

    <python> -m unittest discover -s plugins/kochen/tests

Die Form steht im Datenmodell unter „Was hochgeladen wird“. Die erwarteten
Werte stehen hier ausgeschrieben, nicht aus der Rezeptsammlung berechnet.
"""

from __future__ import annotations

import json
import unittest

from arbeitsordner import (
    FORMATVERSION, QUELLE_BUCH, REZEPT_BUCH, SAMMLUNG, SAMMLUNG_MARKER,
    fuehre_aus, inhalt, leerer_ordner, rezeptsammlung, schreibe, schreibe_json,
)

BUCH = "rezepte/re-010001-kichererbsencurry.md"
QBUCH = "quellen/qu-010001-erfundenes-currybuch.md"


class HochladenTest(unittest.TestCase):

    def setUp(self):
        self.wurzel = rezeptsammlung(self)
        self.nach = leerer_ordner(self) / "hochladen"

    def schreibe_form(self):
        return fuehre_aus("hochladen.py", "schreiben", "--nach", self.nach, "--wurzel", self.wurzel)

    def schreibe_und_lies(self, pfad: str) -> dict:
        lauf = self.schreibe_form()
        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        return json.loads((self.nach / pfad).read_text(encoding="utf-8"))

    def dateien(self) -> set[str]:
        return {p.relative_to(self.nach).as_posix() for p in self.nach.rglob("*") if p.is_file()}


class Form(HochladenTest):

    def test_ein_rezept_aus_einem_buch(self):
        self.assertEqual(self.schreibe_und_lies("rezepte/re-010001.json"), {
            "formatversion": 1,
            "kennung": "re-010001",
            "titel": "Kichererbsencurry",
            "sprache": "de",
            "quelle": "qu-010001",
            "seite": "112",
            "portionen": 4,
            "bilder": [],
            "erfasser": "01",
            "erfasst": "2026-12-20",
            "kueche": [{"de": "Indisch", "en": "Indian"}],
            "gerichtart": ["hauptgericht"],
            "hauptzutaten": [{"de": "Kichererbsen", "en": "chickpeas"}],
            "aufwand": "mittel",
            "zeit_aktiv": 20,
            "zeit_gesamt": 45,
            "schlagworte": {"de": ["Curry", "vegetarisch"], "en": ["curry", "vegetarian"]},
            "zutaten": [
                {"de": "Kichererbsen, gekocht", "en": "chickpeas, cooked", "menge": 480,
                 "einheit": "g"},
                {"de": "Kokosmilch", "en": "coconut milk", "menge": 400, "einheit": "ml"},
                {"de": "Zwiebel", "en": "onion", "menge": 1, "einheit": "stueck"},
                {"de": "Salz", "en": "salt"},
            ],
            "grundrezepte": [],
            "rezepttext": "# Kichererbsencurry\n\n"
                          "Die Zwiebel fein hacken und in Öl glasig dünsten. Kichererbsen und\n"
                          "Kokosmilch dazugeben, 20 Minuten köcheln lassen, mit Salz abschmecken.",
        })

    def test_ein_rezept_von_einer_webseite_ohne_seine_sicherungskopie(self):
        rezept = self.schreibe_und_lies("rezepte/re-010002.json")

        self.assertEqual(rezept["adresse"], "https://rezepte.example.com/coconut-rice")
        self.assertEqual(rezept["bilder"], ["bilder/re-010002-1.jpg"])
        self.assertEqual(rezept["grundrezepte"], ["re-010001"])
        self.assertEqual(rezept.keys() & {"sicherung", "seite", "zeit_aktiv"}, set())

    def test_leere_felder_fehlen(self):
        # `zeit_aktiv:` ohne Wert besteht die Prüfung und heißt dasselbe wie kein Feld.
        text = REZEPT_BUCH.replace("zeit_aktiv: 20", "zeit_aktiv:")
        text = text.replace("grundrezepte: []", "grundrezepte:\nbilder:")
        text = text.replace("    en: salt\n", "    en: salt\n    menge:\n    einheit:\n")
        schreibe(self.wurzel / BUCH, text)

        rezept = self.schreibe_und_lies("rezepte/re-010001.json")

        self.assertNotIn("zeit_aktiv", rezept)
        self.assertEqual((rezept["grundrezepte"], rezept["bilder"]), ([], []))
        self.assertEqual(rezept["zutaten"][-1], {"de": "Salz", "en": "salt"})

    def test_eine_quelle_ohne_ihre_notiz(self):
        schreibe(self.wurzel / QBUCH, QUELLE_BUCH + "\nGeschenk, Umschlag fehlt.\n")

        self.assertEqual(self.schreibe_und_lies("quellen/qu-010001.json"), {
            "formatversion": 1,
            "kennung": "qu-010001",
            "art": "buch",
            "titel": "Erfundenes Currybuch",
            "autor": "Erna Beispiel",
            "verlag": "Testverlag",
            "isbn": "9783161484100",
            "sprache": "de",
            "standort": "Regal in der Küche",
            "erfasser": "01",
            "erfasst": "2026-12-20",
        })

    def test_ein_bild_als_text(self):
        # Die vier Bytes FF D8 FF D9 aus arbeitsordner.py.
        self.assertEqual(self.schreibe_und_lies("bilder/re-010002-1.jpg.json"), {
            "formatversion": 1,
            "pfad": "bilder/re-010002-1.jpg",
            "typ": "image/jpeg",
            "daten": "/9j/2Q==",
        })

    def test_nur_was_rezepte_und_quellen_nennen(self):
        schreibe(self.wurzel / QBUCH, QUELLE_BUCH.replace(
            "standort:", "cover: bilder/qu-010001-cover.png\nstandort:"))
        (self.wurzel / "bilder" / "qu-010001-cover.png").write_bytes(b"\x89PNG\r\n\x1a\n")
        (self.wurzel / "bilder" / "uebrig.jpg").write_bytes(b"\xff\xd8\xff\xd9")

        cover = self.schreibe_und_lies("bilder/qu-010001-cover.png.json")

        self.assertEqual(cover["typ"], "image/png")
        self.assertEqual(self.dateien(), {
            "rezepte/re-010001.json", "rezepte/re-010002.json", "rezepte/re-020001.json",
            "quellen/qu-010001.json", "quellen/qu-010002.json", "quellen/qu-020001.json",
            "bilder/re-010002-1.jpg.json", "bilder/qu-010001-cover.png.json",
        })


class Ablehnen(HochladenTest):

    def lehnt_ab(self, *worte: str) -> None:
        vorher = inhalt(self.wurzel)

        lauf = self.schreibe_form()

        self.assertEqual(lauf.returncode, 2, lauf.stdout)
        for wort in worte:
            self.assertIn(wort, lauf.stderr)
        self.assertFalse(self.nach.exists())
        self.assertEqual(inhalt(self.wurzel), vorher)

    def test_bei_einem_verstoss(self):
        schreibe(self.wurzel / BUCH, REZEPT_BUCH.replace("portionen: 4", "portionen: 0"))

        self.lehnt_ab(f"{BUCH}: portionen:")

    def test_bei_einer_neueren_formatversion(self):
        schreibe_json(self.wurzel / SAMMLUNG_MARKER,
                      SAMMLUNG | {"formatversion": FORMATVERSION + 1})

        self.lehnt_ab(f"Formatversion {FORMATVERSION + 1}", "/plugin update kochen")

    def test_ein_bild_das_zu_gross_ist(self):
        bild = self.wurzel / "bilder" / "re-010002-1.jpg"
        bild.write_bytes(b"\xff\xd8\xff" + bytes(1_490_000 - 2))

        self.lehnt_ab("bilder/re-010002-1.jpg", "1,49 MB")

        bild.write_bytes(b"\xff\xd8\xff" + bytes(1_490_000 - 3))
        self.assertEqual(self.schreibe_form().returncode, 0)

    def test_ein_bild_das_keines_ist(self):
        (self.wurzel / "bilder" / "re-010002-1.jpg").write_bytes(b"%PDF-1.7")

        self.lehnt_ab("bilder/re-010002-1.jpg", "kein Bild")

    def test_ein_ordner_in_der_rezeptsammlung(self):
        self.nach = self.wurzel / "hochladen"

        self.lehnt_ab("liegt in der Rezeptsammlung")

    def test_ein_ordner_in_dem_schon_etwas_liegt(self):
        # Sonst bliebe eine Datei liegen, den es in der Sammlung nicht mehr gibt.
        alt = schreibe(self.nach / "rezepte" / "re-019999.json", "{}\n")

        lauf = self.schreibe_form()

        self.assertEqual(lauf.returncode, 2)
        self.assertIn("neuer oder leerer Ordner", lauf.stderr)
        self.assertEqual([*self.nach.rglob("*.json")], [alt])


if __name__ == "__main__":
    unittest.main()
