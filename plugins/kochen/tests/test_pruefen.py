"""Prüft `pruefen.py` gegen künstliche Rezeptsammlungen.

    <python> -m unittest discover -s plugins/kochen/tests

Jeder Fall verbiegt eine Datei aus `arbeitsordner.py` an genau einer Stelle
und erwartet genau eine Meldung, die Datei und Feld nennt. So sieht man an
einem roten Test sofort, welche Regel des Datenmodells nicht mehr greift.
"""

from __future__ import annotations

import copy
import unittest

from arbeitsordner import (
    FORMATVERSION, QUELLE_BUCH, QUELLE_DOKUMENT, QUELLE_WEBSEITE,
    REZEPT_BUCH, REZEPT_EIGEN, REZEPT_WEBSEITE, SAMMLUNG, SAMMLUNG_MARKER,
    fuehre_aus, inhalt, rezeptsammlung, schreibe, verstoesse,
)

BUCH = "rezepte/re-010001-kichererbsencurry.md"
WEB = "rezepte/re-010002-coconut-rice.md"
EIGEN = "rezepte/re-020001-omas-pfannkuchen.md"
QBUCH = "quellen/qu-010001-erfundenes-currybuch.md"
QWEB = "quellen/qu-010002-beispielrezepte.md"
QDOK = "quellen/qu-020001-erfundenes-workbook.md"

# (Name, Datei, Text vorher, Text nachher, erwarteter Anfang der Meldung)
# Der Text vorher kommt genau einmal in der Datei vor.
FAELLE_REZEPT = [
    ("kennung fehlt", BUCH, REZEPT_BUCH, "kennung: re-010001\n", "", f"{BUCH}: kennung:"),
    ("kennung falsch geformt", BUCH, REZEPT_BUCH, "kennung: re-010001", "kennung: re-10001",
     f"{BUCH}: kennung:"),
    ("kennung passt nicht zum Dateinamen", BUCH, REZEPT_BUCH, "kennung: re-010001",
     "kennung: re-010009", f"{BUCH}: kennung:"),
    ("titel fehlt", BUCH, REZEPT_BUCH, "titel: Kichererbsencurry\n", "", f"{BUCH}: titel:"),
    ("sprache unbekannt", BUCH, REZEPT_BUCH, "sprache: de", "sprache: deutsch",
     f"{BUCH}: sprache:"),
    ("quelle gibt es nicht", BUCH, REZEPT_BUCH, "quelle: qu-010001", "quelle: qu-019999",
     f"{BUCH}: quelle:"),
    ("seite fehlt beim Buch", BUCH, REZEPT_BUCH, "seite: 112\n", "", f"{BUCH}: seite:"),
    ("adresse beim Buch", BUCH, REZEPT_BUCH, "seite: 112\n",
     "seite: 112\nadresse: https://example.com/x\n", f"{BUCH}: adresse:"),
    ("adresse fehlt bei der Webseite", WEB, REZEPT_WEBSEITE,
     "adresse: https://rezepte.example.com/coconut-rice\n", "", f"{WEB}: adresse:"),
    ("adresse ist keine Adresse", WEB, REZEPT_WEBSEITE,
     "adresse: https://rezepte.example.com/coconut-rice", "adresse: rezepte.example.com",
     f"{WEB}: adresse:"),
    ("adresse mit Zählparameter", WEB, REZEPT_WEBSEITE,
     "adresse: https://rezepte.example.com/coconut-rice",
     "adresse: https://rezepte.example.com/coconut-rice?utm_source=x", f"{WEB}: adresse:"),
    ("sicherung fehlt bei der Webseite", WEB, REZEPT_WEBSEITE,
     "sicherung: sicherungen/re-010002.html\n", "", f"{WEB}: sicherung:"),
    ("sicherung gibt es nicht", WEB, REZEPT_WEBSEITE,
     "sicherung: sicherungen/re-010002.html", "sicherung: sicherungen/weg.html",
     f"{WEB}: sicherung:"),
    ("seite nicht vergleichbar", BUCH, REZEPT_BUCH, "seite: 112", "seite: 112 f.",
     f"{BUCH}: seite:"),
    ("seite bei der Webseite", WEB, REZEPT_WEBSEITE, "portionen: 2", "seite: 3\nportionen: 2",
     f"{WEB}: seite:"),
    ("seite bei eigen", EIGEN, REZEPT_EIGEN, "quelle: eigen", "quelle: eigen\nseite: 3",
     f"{EIGEN}: seite:"),
    ("portionen fehlt", BUCH, REZEPT_BUCH, "portionen: 4\n", "", f"{BUCH}: portionen:"),
    ("portionen null", BUCH, REZEPT_BUCH, "portionen: 4", "portionen: 0",
     f"{BUCH}: portionen:"),
    # Für die App sind das drei verschiedene Bilder, unter Windows ist es eine Datei.
    ("bild anders geschrieben als die Datei", WEB, REZEPT_WEBSEITE,
     "bilder: [bilder/re-010002-1.jpg]", "bilder: [bilder/RE-010002-1.JPG]", f"{WEB}: bilder[1]:"),
    ("bild mit Backslash", WEB, REZEPT_WEBSEITE, "bilder: [bilder/re-010002-1.jpg]",
     "bilder: [bilder\\re-010002-1.jpg]", f"{WEB}: bilder[1]:"),
    ("bild mit Umweg", WEB, REZEPT_WEBSEITE, "bilder: [bilder/re-010002-1.jpg]",
     "bilder: [bilder/./re-010002-1.jpg]", f"{WEB}: bilder[1]:"),
    ("bild gibt es nicht", WEB, REZEPT_WEBSEITE, "bilder: [bilder/re-010002-1.jpg]",
     "bilder: [bilder/re-010002-1.jpg, bilder/weg.jpg]", f"{WEB}: bilder[2]:"),
    ("erfasser ohne Anführungszeichen", BUCH, REZEPT_BUCH, 'erfasser: "01"', "erfasser: 01",
     f"{BUCH}: erfasser:"),
    ("erfasser passt nicht zur kennung", BUCH, REZEPT_BUCH, 'erfasser: "01"', 'erfasser: "02"',
     f"{BUCH}: erfasser:"),
    ("erfasst kein Datum", BUCH, REZEPT_BUCH, "erfasst: 2026-12-20", "erfasst: 2026-13-40",
     f"{BUCH}: erfasst:"),
    ("kueche leer", BUCH, REZEPT_BUCH, "kueche:\n  - de: Indisch\n    en: Indian\n",
     "kueche: []\n", f"{BUCH}: kueche:"),
    ("kueche ohne englisch", BUCH, REZEPT_BUCH, "    en: Indian\n", "",
     f"{BUCH}: kueche[1].en:"),
    ("gerichtart unbekannt", BUCH, REZEPT_BUCH, "gerichtart: [hauptgericht]",
     "gerichtart: [hauptspeise]", f"{BUCH}: gerichtart:"),
    ("hauptzutaten fehlen", BUCH, REZEPT_BUCH,
     "hauptzutaten:\n  - de: Kichererbsen\n    en: chickpeas\n", "", f"{BUCH}: hauptzutaten:"),
    ("aufwand unbekannt", BUCH, REZEPT_BUCH, "aufwand: mittel", "aufwand: schwer",
     f"{BUCH}: aufwand:"),
    ("zeit_gesamt fehlt", BUCH, REZEPT_BUCH, "zeit_gesamt: 45\n", "", f"{BUCH}: zeit_gesamt:"),
    ("zeit_aktiv länger als gesamt", BUCH, REZEPT_BUCH, "zeit_aktiv: 20", "zeit_aktiv: 50",
     f"{BUCH}: zeit_aktiv:"),
    ("schlagworte ohne englisch", BUCH, REZEPT_BUCH, "  en: [curry, vegetarian]\n", "",
     f"{BUCH}: schlagworte.en:"),
    ("zutaten fehlen", EIGEN, REZEPT_EIGEN,
     "zutaten:\n  - de: Mehl\n    en: flour\n    menge: 250\n    einheit: g\n", "",
     f"{EIGEN}: zutaten:"),
    ("einheit nicht metrisch", BUCH, REZEPT_BUCH, "    menge: 400\n    einheit: ml",
     "    menge: 1\n    einheit: cup", f"{BUCH}: zutaten[2].einheit:"),
    ("menge ohne einheit", BUCH, REZEPT_BUCH, "    menge: 1\n    einheit: stueck\n",
     "    menge: 1\n", f"{BUCH}: zutaten[3]:"),
    ("menge keine Zahl", BUCH, REZEPT_BUCH, "    menge: 480", "    menge: viel",
     f"{BUCH}: zutaten[1].menge:"),
    ("zutat mit unbekanntem Feld", BUCH, REZEPT_BUCH, "    en: salt\n",
     "    en: salt\n    notiz: nach Geschmack\n", f"{BUCH}: zutaten[4].notiz:"),
    ("grundrezept gibt es nicht", WEB, REZEPT_WEBSEITE, "grundrezepte: [re-010001]",
     "grundrezepte: [re-010099]", f"{WEB}: grundrezepte[1]:"),
    ("unbekanntes Feld", BUCH, REZEPT_BUCH, "portionen: 4", "portionen: 4\nportion: 4",
     f"{BUCH}: portion:"),
    ("Rezepttext geändert", BUCH, REZEPT_BUCH, "20 Minuten köcheln", "25 Minuten köcheln",
     f"{BUCH}: Rezepttext:"),
    ("Tippfehler im Rezepttext behoben", WEB, REZEPT_WEBSEITE, "Rinse 1 cup of rice",
     "Rinse 1 cup rice", f"{WEB}: Rezepttext:"),
    ("pruefsumme fehlt", EIGEN, REZEPT_EIGEN, 'pruefsumme: "1089a2a815947715"\n', "", f"{EIGEN}: pruefsumme:"),
    ("pruefsumme falsch geformt", EIGEN, REZEPT_EIGEN, 'pruefsumme: "1089a2a815947715"', "pruefsumme: neu",
     f"{EIGEN}: pruefsumme:"),
    ("Rezepttext fehlt", EIGEN, REZEPT_EIGEN,
     "Alles verrühren und in der Pfanne ausbacken.\n", "", f"{EIGEN}: Rezepttext:"),
]

FAELLE_QUELLE = [
    ("art unbekannt", QBUCH, QUELLE_BUCH, "art: buch", "art: zeitschrift", f"{QBUCH}: art:"),
    ("autor fehlt beim Buch", QBUCH, QUELLE_BUCH, "autor: Erna Beispiel\n", "",
     f"{QBUCH}: autor:"),
    ("isbn mit falscher Prüfziffer", QBUCH, QUELLE_BUCH, 'isbn: "9783161484100"',
     'isbn: "9783161484101"', f"{QBUCH}: isbn:"),
    ("isbn bei der Webseite", QWEB, QUELLE_WEBSEITE, "sprache: en",
     'sprache: en\nisbn: "9783161484100"', f"{QWEB}: isbn:"),
    ("adresse fehlt bei der Webseite", QWEB, QUELLE_WEBSEITE,
     "adresse: https://rezepte.example.com\n", "", f"{QWEB}: adresse:"),
    ("standort bei der Webseite", QWEB, QUELLE_WEBSEITE, "sprache: en",
     "sprache: en\nstandort: Regal", f"{QWEB}: standort:"),
    ("cover gibt es nicht", QBUCH, QUELLE_BUCH, "sprache: de",
     "sprache: de\ncover: bilder/weg.jpg", f"{QBUCH}: cover:"),
    ("kennung falsch", QBUCH, QUELLE_BUCH, "kennung: qu-010001", "kennung: re-010001",
     f"{QBUCH}: kennung:"),
    ("titel fehlt", QDOK, QUELLE_DOKUMENT, "titel: Erfundenes Workbook\n", "",
     f"{QDOK}: titel:"),
]

FAELLE_SYNTAX = [
    ("Wert mit Doppelpunkt", BUCH, REZEPT_BUCH, "titel: Kichererbsencurry",
     "titel: Curry: schnell", f"{BUCH}: Zeile 3:"),
    ("Tabulator", BUCH, REZEPT_BUCH, "    en: Indian", "\ten: Indian", f"{BUCH}: Zeile"),
    ("Feld doppelt", BUCH, REZEPT_BUCH, "portionen: 4", "portionen: 4\nportionen: 2",
     f"{BUCH}: Zeile 8:"),
    ("ohne Frontmatter", EIGEN, REZEPT_EIGEN, "---\nkennung", "kennung",
     f"{EIGEN}: Frontmatter:"),
    ("Anführungszeichen nicht geschlossen", EIGEN, REZEPT_EIGEN, "titel: Omas Pfannkuchen",
     'titel: "Omas Pfannkuchen\\"', f"{EIGEN}: Zeile 3:"),
    ("leerer Listenpunkt", EIGEN, REZEPT_EIGEN, "gerichtart: [hauptgericht, dessert]",
     "gerichtart:\n  -\n  - dessert", f"{EIGEN}: gerichtart:"),
    ("True groß geschrieben", EIGEN, REZEPT_EIGEN, "aufwand: leicht", "aufwand: True",
     f"{EIGEN}: Zeile"),
    ("yes", EIGEN, REZEPT_EIGEN, "aufwand: leicht", "aufwand: yes", f"{EIGEN}: Zeile"),
    ("Zahl mit Exponent", EIGEN, REZEPT_EIGEN, "portionen: 2", "portionen: 2e1",
     f"{EIGEN}: Zeile"),
]

# Werte, die genau so gelesen werden müssen, sonst stimmt der Rest der Datei nicht.
FAELLE_GELESEN = [
    ("maskiertes Anführungszeichen vor #", EIGEN, REZEPT_EIGEN,
     "titel: Omas Pfannkuchen", 'titel: "Omas \\"Pfannkuchen\\" #1"'),
    ("maskiertes Anführungszeichen in der Liste", EIGEN, REZEPT_EIGEN,
     "  de: [süß]", '  de: ["süß \\", sehr", lecker]'),
    ("--- mit Leerzeichen dahinter", EIGEN, REZEPT_EIGEN, "grundrezepte: []\n---",
     "grundrezepte: []\n--- "),
]


def verbiege(test, wurzel, datei, original, vorher, nachher):
    test.assertEqual(original.count(vorher), 1, vorher)
    schreibe(wurzel / datei, original.replace(vorher, nachher))


class SauberePruefung(unittest.TestCase):

    def test_eine_saubere_rezeptsammlung_besteht(self):
        wurzel = rezeptsammlung(self)

        lauf = fuehre_aus("pruefen.py", "--wurzel", wurzel)

        self.assertEqual(lauf.returncode, 0, lauf.stdout + lauf.stderr)
        self.assertEqual(verstoesse(lauf.stdout), [])
        self.assertIn("3 Rezepte", lauf.stdout)
        self.assertIn("3 Quellen", lauf.stdout)
        self.assertIn("Keine Verstöße", lauf.stdout)

    def test_eine_frisch_angelegte_rezeptsammlung_besteht(self):
        wurzel = rezeptsammlung(self, mit_beispielen=False)

        lauf = fuehre_aus("pruefen.py", "--wurzel", wurzel)

        self.assertEqual(lauf.returncode, 0, lauf.stdout + lauf.stderr)

    def test_prueft_nichts_weg_und_schreibt_nichts(self):
        wurzel = rezeptsammlung(self)
        verbiege(self, wurzel, BUCH, REZEPT_BUCH, "portionen: 4", "portionen: 0")
        vorher = inhalt(wurzel)

        fuehre_aus("pruefen.py", "--wurzel", wurzel)

        self.assertEqual(inhalt(wurzel), vorher)


class Verstoesse(unittest.TestCase):

    def pruefe_faelle(self, faelle):
        for name, datei, original, vorher, nachher, erwartet in faelle:
            with self.subTest(name):
                wurzel = rezeptsammlung(self)
                verbiege(self, wurzel, datei, original, vorher, nachher)

                lauf = fuehre_aus("pruefen.py", "--wurzel", wurzel)

                meldungen = verstoesse(lauf.stdout)
                self.assertEqual(lauf.returncode, 1, lauf.stdout + lauf.stderr)
                self.assertEqual(len(meldungen), 1, meldungen)
                self.assertTrue(meldungen[0].startswith(erwartet), meldungen)

    def test_rezept(self):
        self.pruefe_faelle(FAELLE_REZEPT)

    def test_quelle(self):
        self.pruefe_faelle(FAELLE_QUELLE)

    def test_schreibweise_des_frontmatters(self):
        self.pruefe_faelle(FAELLE_SYNTAX)

    def test_liest_was_yaml_genauso_liest(self):
        for name, datei, original, vorher, nachher in FAELLE_GELESEN:
            with self.subTest(name):
                wurzel = rezeptsammlung(self)
                verbiege(self, wurzel, datei, original, vorher, nachher)

                lauf = fuehre_aus("pruefen.py", "--wurzel", wurzel)

                self.assertEqual(lauf.returncode, 0, lauf.stdout + lauf.stderr)

    def test_kein_kommentar_hinter_maskiertem_anfuehrungszeichen(self):
        # Die Meldung zeigt den gelesenen Wert. Endete er beim maskierten
        # Anführungszeichen, fehlte das #1.
        wurzel = rezeptsammlung(self)
        verbiege(self, wurzel, EIGEN, REZEPT_EIGEN, "aufwand: leicht", 'aufwand: "a\\" #1"')

        lauf = fuehre_aus("pruefen.py", "--wurzel", wurzel)

        meldungen = verstoesse(lauf.stdout)
        self.assertEqual(len(meldungen), 1, lauf.stdout + lauf.stderr)
        self.assertIn('a" #1', meldungen[0])

    def test_pfade_ausserhalb_ihres_ordners(self):
        faelle = [
            ("bild", WEB, REZEPT_WEBSEITE, "bilder: [bilder/re-010002-1.jpg]",
             "bilder: [sicherungen/re-010002.html]", f"{WEB}: bilder[1]:"),
            ("sicherung", WEB, REZEPT_WEBSEITE, "sicherung: sicherungen/re-010002.html",
             "sicherung: bilder/re-010002-1.jpg", f"{WEB}: sicherung:"),
            ("bild darüber", WEB, REZEPT_WEBSEITE, "bilder: [bilder/re-010002-1.jpg]",
             "bilder: [bilder/../bilder/re-010002-1.jpg]", f"{WEB}: bilder[1]:"),
        ]
        self.pruefe_faelle([(n, d, o, v, a, e) for n, d, o, v, a, e in faelle])

    def test_adresse_einer_webseite_nur_einmal_gemeldet(self):
        self.pruefe_faelle([("adresse keine Adresse", QWEB, QUELLE_WEBSEITE,
                             "adresse: https://rezepte.example.com", "adresse: 42",
                             f"{QWEB}: adresse:")])

    def test_dieselbe_adresse_in_zwei_rezepten(self):
        wurzel = rezeptsammlung(self)
        schreibe(wurzel / "rezepte" / "re-010003-rice.md", REZEPT_WEBSEITE
                 .replace("kennung: re-010002", "kennung: re-010003")
                 .replace("https://rezepte.example.com/coconut-rice",
                          "http://www.rezepte.example.com/coconut-rice/"))

        lauf = fuehre_aus("pruefen.py", "--wurzel", wurzel)

        gemeldet = verstoesse(lauf.stdout)
        self.assertEqual(len(gemeldet), 1, lauf.stdout)
        self.assertTrue(gemeldet[0].startswith("rezepte/re-010003-rice.md: adresse:"), gemeldet)
        self.assertIn(WEB, gemeldet[0])

    def test_dieselbe_webseite_in_zwei_quellen(self):
        wurzel = rezeptsammlung(self)
        schreibe(wurzel / "quellen" / "qu-010003.md", QUELLE_WEBSEITE
                 .replace("qu-010002", "qu-010003")
                 .replace("https://rezepte.example.com", "https://www.rezepte.example.com/start"))

        lauf = fuehre_aus("pruefen.py", "--wurzel", wurzel)

        gemeldet = verstoesse(lauf.stdout)
        self.assertEqual(len(gemeldet), 1, lauf.stdout)
        self.assertTrue(gemeldet[0].startswith("quellen/qu-010003.md: adresse:"), gemeldet)
        self.assertIn(QWEB, gemeldet[0])

    def test_dieselbe_seite_desselben_buchs_in_zwei_rezepten(self):
        for seite, titel, doppelt in (('"111-112"', "Kichererbsen-Curry", True),
                                      ('"111-112"', "KICHERERBSENCURRY", True),
                                      ("112", "Raita", False),
                                      ("113", "Kichererbsencurry", False)):
            with self.subTest(f"{seite} {titel}"):
                wurzel = rezeptsammlung(self)
                schreibe(wurzel / "rezepte" / "re-010003-raita.md", REZEPT_BUCH
                         .replace("kennung: re-010001", "kennung: re-010003")
                         .replace("titel: Kichererbsencurry", f"titel: {titel}")
                         .replace("seite: 112", f"seite: {seite}"))

                lauf = fuehre_aus("pruefen.py", "--wurzel", wurzel)

                gemeldet = verstoesse(lauf.stdout)
                self.assertEqual(len(gemeldet), 1 if doppelt else 0, lauf.stdout)
                if doppelt:
                    self.assertTrue(gemeldet[0].startswith("rezepte/re-010003-raita.md: seite:"),
                                    gemeldet)
                    self.assertIn(BUCH, gemeldet[0])

    def test_dasselbe_buch_in_zwei_quellen(self):
        faelle = [
            ("dieselbe ISBN als ISBN-10", '"3-16-148410-X"', "Currybuch", True),
            ("ohne ISBN derselbe Titel", None, "Erfundenes Currybuch", True),
            ("eine andere Ausgabe", '"9780306406157"', "Erfundenes Currybuch", False),
        ]
        for fall, isbn, titel, doppelt in faelle:
            with self.subTest(fall):
                wurzel = rezeptsammlung(self)
                schreibe(wurzel / "quellen" / "qu-010003.md", QUELLE_BUCH
                         .replace("qu-010001", "qu-010003")
                         .replace("titel: Erfundenes Currybuch", f"titel: {titel}")
                         .replace('isbn: "9783161484100"\n', f"isbn: {isbn}\n" if isbn else ""))

                lauf = fuehre_aus("pruefen.py", "--wurzel", wurzel)

                gemeldet = verstoesse(lauf.stdout)
                self.assertEqual(len(gemeldet), 1 if doppelt else 0, lauf.stdout)
                if doppelt:
                    self.assertTrue(gemeldet[0].startswith("quellen/qu-010003.md: titel:"), gemeldet)
                    self.assertIn(QBUCH, gemeldet[0])

    def test_doppelte_kennung(self):
        wurzel = rezeptsammlung(self)
        schreibe(wurzel / "rezepte" / "re-010001-kichererbsencurry-kopie.md", REZEPT_BUCH)

        lauf = fuehre_aus("pruefen.py", "--wurzel", wurzel)

        # Welche der beiden die Meldung trägt, ist gleich; sie nennt beide.
        meldungen = verstoesse(lauf.stdout)
        self.assertEqual(len(meldungen), 1, meldungen)
        self.assertIn(": kennung: re-010001", meldungen[0])
        self.assertIn(BUCH, meldungen[0])
        self.assertIn("re-010001-kichererbsencurry-kopie.md", meldungen[0])

    def test_erfasser_steht_nicht_in_der_markerdatei(self):
        marker = copy.deepcopy(SAMMLUNG)
        marker["erfasser"].pop()
        wurzel = rezeptsammlung(self, marker=marker)
        (wurzel / QDOK).unlink()

        lauf = fuehre_aus("pruefen.py", "--wurzel", wurzel)

        meldungen = verstoesse(lauf.stdout)
        self.assertEqual(len(meldungen), 1, meldungen)
        self.assertTrue(meldungen[0].startswith(f"{EIGEN}: erfasser:"), meldungen)

    def test_meldet_jeden_verstoss_einer_datei(self):
        wurzel = rezeptsammlung(self)
        text = REZEPT_BUCH.replace("portionen: 4", "portionen: 0").replace(
            "aufwand: mittel", "aufwand: schwer")
        schreibe(wurzel / BUCH, text)

        lauf = fuehre_aus("pruefen.py", "--wurzel", wurzel)

        meldungen = verstoesse(lauf.stdout)
        self.assertEqual(len(meldungen), 2, meldungen)
        self.assertTrue(any(m.startswith(f"{BUCH}: portionen:") for m in meldungen))
        self.assertTrue(any(m.startswith(f"{BUCH}: aufwand:") for m in meldungen))


class EinzelneDatei(unittest.TestCase):

    def test_prueft_nur_die_genannte_datei_und_findet_die_wurzel_selbst(self):
        wurzel = rezeptsammlung(self)
        verbiege(self, wurzel, BUCH, REZEPT_BUCH, "portionen: 4", "portionen: 0")
        verbiege(self, wurzel, EIGEN, REZEPT_EIGEN, "aufwand: leicht", "aufwand: schwer")

        lauf = fuehre_aus("pruefen.py", wurzel / EIGEN)

        meldungen = verstoesse(lauf.stdout)
        self.assertEqual(len(meldungen), 1, lauf.stdout + lauf.stderr)
        self.assertTrue(meldungen[0].startswith(f"{EIGEN}: aufwand:"))

    def test_ein_relativer_pfad_gilt_ab_der_wurzel(self):
        wurzel = rezeptsammlung(self)
        verbiege(self, wurzel, EIGEN, REZEPT_EIGEN, "aufwand: leicht", "aufwand: schwer")

        lauf = fuehre_aus("pruefen.py", "--wurzel", wurzel, EIGEN, cwd=wurzel.parent)

        meldungen = verstoesse(lauf.stdout)
        self.assertEqual(len(meldungen), 1, lauf.stdout + lauf.stderr)
        self.assertTrue(meldungen[0].startswith(f"{EIGEN}: aufwand:"))

    def test_eine_datei_ausserhalb_von_rezepten_und_quellen(self):
        wurzel = rezeptsammlung(self)
        notiz = schreibe(wurzel / "bilder" / "notiz.md", REZEPT_EIGEN)

        lauf = fuehre_aus("pruefen.py", "--wurzel", wurzel, notiz)

        self.assertNotEqual(lauf.returncode, 0)
        self.assertIn("rezepte/", lauf.stdout + lauf.stderr)


class Markerdatei(unittest.TestCase):

    def test_rezeptsammlung(self):
        faelle = [
            ("formatversion fehlt", lambda d: d.pop("formatversion"), "formatversion:"),
            ("formatversion kein int", lambda d: d.update(formatversion="1"), "formatversion:"),
            ("name fehlt", lambda d: d.pop("name"), "name:"),
            ("nummer einstellig", lambda d: d["erfasser"][1].update(nummer="2"),
             "erfasser[2].nummer:"),
            ("nummer doppelt", lambda d: d["erfasser"][1].update(nummer="01"),
             "erfasser[2].nummer:"),
            ("unbekanntes Feld", lambda d: d.update(rechner=[]), "rechner:"),
        ]
        for name, aendern, feld in faelle:
            with self.subTest(name):
                marker = copy.deepcopy(SAMMLUNG)
                aendern(marker)
                wurzel = rezeptsammlung(self, marker=marker, mit_beispielen=False)

                lauf = fuehre_aus("pruefen.py", "--wurzel", wurzel)

                meldungen = verstoesse(lauf.stdout)
                self.assertEqual(lauf.returncode, 1, lauf.stdout + lauf.stderr)
                self.assertEqual(len(meldungen), 1, meldungen)
                self.assertTrue(meldungen[0].startswith(f"{SAMMLUNG_MARKER}: {feld}"), meldungen)

    def test_markerdatei_kein_json(self):
        wurzel = rezeptsammlung(self, mit_beispielen=False)
        (wurzel / SAMMLUNG_MARKER).write_text("{ formatversion: 1 }", encoding="utf-8")

        lauf = fuehre_aus("pruefen.py", "--wurzel", wurzel)

        self.assertNotEqual(lauf.returncode, 0)
        self.assertIn("kein gültiges JSON", lauf.stdout + lauf.stderr)

    def test_ohne_markerdatei(self):
        wurzel = rezeptsammlung(self)
        (wurzel / SAMMLUNG_MARKER).unlink()

        lauf = fuehre_aus("pruefen.py", "--wurzel", wurzel)

        self.assertNotEqual(lauf.returncode, 0)
        self.assertIn(SAMMLUNG_MARKER, lauf.stderr)


class NeuereFormatversion(unittest.TestCase):

    def test_prueft_nicht_und_sagt_dass_das_plugin_zu_alt_ist(self):
        neuer = dict(SAMMLUNG, formatversion=FORMATVERSION + 1, neues_feld=True)
        wurzel = rezeptsammlung(self, marker=neuer)
        vorher = inhalt(wurzel)

        lauf = fuehre_aus("pruefen.py", "--wurzel", wurzel)

        self.assertEqual(lauf.returncode, 2, lauf.stdout + lauf.stderr)
        self.assertEqual(verstoesse(lauf.stdout), [])
        self.assertIn(f"Formatversion {FORMATVERSION + 1}", lauf.stderr)
        self.assertIn("/plugin update kochen@christiansieracki-skills", lauf.stderr)
        self.assertEqual(inhalt(wurzel), vorher)


if __name__ == "__main__":
    unittest.main()
