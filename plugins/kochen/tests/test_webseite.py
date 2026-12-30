"""Prüft `webseite.py` gegen eine lokale Testseite und künstliche Rezeptsammlungen.

    <python> -m unittest discover -s plugins/kochen/tests
"""

from __future__ import annotations

import unittest
from pathlib import Path

from arbeitsordner import (
    FORMATVERSION, QUELLE_WEBSEITE, REZEPT_WEBSEITE, SAMMLUNG, fuehre_aus, inhalt,
    leerer_ordner, rezeptsammlung, schreibe,
)
from testseite import JPEG, WEBP, Testseite, png

# Eine Rezeptseite, wie Rezeptportale sie ausliefern: strukturierte Daten in
# einem @graph, das Rezept noch einmal im Text, dazu Navigation und Skripte.
PFANNKUCHEN = """\
<!DOCTYPE html>
<html lang="en-US">
<head>
<title>Fluffy Pancakes | Example Kitchen</title>
<meta property="og:site_name" content="Example Kitchen">
<meta property="og:image" content="/img/fertig.jpg">
<script>var werbung = "nicht im Text";</script>
<script type="application/ld+json">
{"@context": "https://schema.org", "@graph": [
  {"@type": "WebSite", "name": "Example Kitchen"},
  {"@type": ["Recipe", "NewsArticle"],
   "name": "Fluffy Pancakes",
   "author": {"@type": "Person", "name": "Pat Example"},
   "recipeYield": ["4", "4 servings"],
   "prepTime": "PT10M", "totalTime": "PT25M",
   "image": ["/img/fertig.jpg"],
   "recipeIngredient": ["1 &frac12; cups flour", "2 tbsp sugar", "1 cup milk"],
   "recipeInstructions": [
     {"@type": "HowToSection", "name": "Batter", "itemListElement": [
       {"@type": "HowToStep", "text": "Whisk the flour &amp; sugar.", "image": {
          "@type": "ImageObject", "url": "/img/schritt.png"}},
       {"@type": "HowToStep", "text": "<p>Stir in the milk.</p>"}]},
     {"@type": "HowToSection", "name": "Frying", "itemListElement": [
       {"@type": "HowToStep", "text": "Fry at 350°F until golden."}]}]}
]}
</script>
</head>
<body>
<nav><a href="/">Home</a><img src="/img/logo.png" alt="Logo"></nav>
<h1>Fluffy Pancakes</h1>
<p>Best eaten <b>right</b> away.</p>
<img data-src="/img/teller.webp" src="data:image/gif;base64,R0lGOD" alt="Plate of pancakes">
<img src="/img/fertig.jpg" alt="Fertig">
<h2>Ingredients</h2>
<ul><li>1 ½ cups flour</li><li>2 tbsp sugar</li><li>1 cup milk</li></ul>
</body>
</html>
"""


def pfannkuchenseite(test: unittest.TestCase) -> tuple[Testseite, str]:
    seite = Testseite(test)
    seite.liefere("/img/fertig.jpg", JPEG, "image/jpeg")
    seite.liefere("/img/schritt.png", png(1), "image/png")
    seite.liefere("/img/teller.webp", WEBP, "image/webp")
    seite.liefere("/img/logo.png", png(2), "image/png")
    return seite, seite.liefere("/fluffy-pancakes", PFANNKUCHEN)


class Holen(unittest.TestCase):

    def setUp(self):
        self.wurzel = rezeptsammlung(self)
        self.zwischen = leerer_ordner(self) / "seite"

    def hole(self, adresse: str):
        return fuehre_aus("webseite.py", "holen", "--adresse", adresse,
                          "--nach", self.zwischen, "--wurzel", self.wurzel)

    def test_nennt_die_strukturierten_daten_im_wortlaut_der_seite(self):
        _, adresse = pfannkuchenseite(self)
        vorher = inhalt(self.wurzel)

        lauf = self.hole(adresse)

        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        for zeile in ("name: Fluffy Pancakes", "author: Pat Example",
                      "recipeYield: 4 | 4 servings", "totalTime: PT25M",
                      "  1 ½ cups flour", "  2 tbsp sugar",
                      "  [Batter]", "  Whisk the flour & sugar.", "  Stir in the milk.",
                      "  [Frying]", "  Fry at 350°F until golden."):
            self.assertIn(zeile, lauf.stdout.splitlines())
        # Vor der Freigabe steht nichts in der Rezeptsammlung.
        self.assertEqual(inhalt(self.wurzel), vorher)

    def test_legt_seite_text_und_alle_bilder_in_den_zwischenordner(self):
        _, adresse = pfannkuchenseite(self)

        lauf = self.hole(adresse)

        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        # Das Bild aus den Rezeptdaten steht noch zweimal auf der Seite und
        # kommt einmal; das Logo in der Navigation kommt nicht.
        self.assertEqual((self.zwischen / "bild-1.jpg").read_bytes(), JPEG)
        self.assertEqual((self.zwischen / "bild-2.png").read_bytes(), png(1))
        self.assertEqual((self.zwischen / "bild-3.webp").read_bytes(), WEBP)
        self.assertEqual(len(list(self.zwischen.glob("bild-*"))), 3)
        self.assertRegex(lauf.stdout, r"bild-1\.jpg .*Rezeptdaten.*Fertig")
        self.assertRegex(lauf.stdout, r"bild-2\.png .*Rezeptdaten, Schritt")
        self.assertRegex(lauf.stdout, r"bild-3\.webp .*Seite.*Plate of pancakes")

        text = (self.zwischen / "seite.txt").read_text(encoding="utf-8")
        self.assertIn("Best eaten right away.\n", text)
        self.assertIn("1 ½ cups flour\n2 tbsp sugar\n", text)
        self.assertNotIn("werbung", text)
        self.assertIn(PFANNKUCHEN, (self.zwischen / "seite.html").read_text(encoding="utf-8-sig"))

    def test_nennt_adresse_webseite_und_sprache(self):
        seite, _ = pfannkuchenseite(self)
        seite.liefere("/p/17", "", status=301, Location="/fluffy-pancakes?utm_source=mail&v=2#top")
        seite.liefere("/fluffy-pancakes?utm_source=mail&v=2", PFANNKUCHEN)

        lauf = self.hole(seite.wurzel + "/p/17")

        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        zeilen = lauf.stdout.splitlines()
        # Die Adresse nach der Weiterleitung, ohne Zählparameter und Sprungmarke.
        self.assertIn(f"Adresse: {seite.wurzel}/fluffy-pancakes?v=2", zeilen)
        self.assertIn("Webseite: Example Kitchen", zeilen)
        self.assertIn(f"Startseite: {seite.wurzel}", zeilen)
        self.assertIn("Sprache: en-US", zeilen)
        self.assertRegex(lauf.stdout, r"(?m)^Quelle: noch keine")

    def test_findet_die_webseite_unter_den_quellen(self):
        seite, adresse = pfannkuchenseite(self)
        schreibe(self.wurzel / "quellen" / "qu-020002-example-kitchen.md", QUELLE_WEBSEITE
                 .replace("qu-010002", "qu-020002")
                 .replace("https://rezepte.example.com", seite.wurzel + "/"))

        lauf = self.hole(adresse)

        self.assertIn("Quelle: qu-020002, quellen/qu-020002-example-kitchen.md",
                      lauf.stdout.splitlines(), lauf.stderr)

    def test_ohne_strukturierte_daten_bleibt_der_text_der_seite(self):
        kaputt = '<script type="application/ld+json">{"@type": "Recipe", </script>'
        verweis = ('<script type="application/ld+json">{"@type": "ItemList", "itemListElement": '
                   '[{"@type": "Recipe", "name": "Ein anderes Rezept"}]}</script>')
        for fall, daten, meldung in (("nichts", "", ""), ("unlesbar", kaputt, "1 Block"),
                                     ("nur Verweise", verweis, "")):
            with self.subTest(fall):
                self.zwischen = leerer_ordner(self)
                seite = Testseite(self)
                seite.liefere("/foto.jpg", JPEG, "image/jpeg")
                adresse = seite.liefere("/linsen", f"""
                    <html lang=de><title>Linsen</title>{daten}<body><h1>Linsensuppe</h1>
                    <p>200 g Linsen<br>1 Prise Salz<p>Alles kochen.<img src=foto.jpg></html>""")

                lauf = self.hole(adresse)

                self.assertEqual(lauf.returncode, 0, lauf.stderr)
                self.assertIn("Keine strukturierten Rezeptdaten", lauf.stdout)
                self.assertIn(meldung, lauf.stdout)
                self.assertEqual((self.zwischen / "seite.txt").read_text(encoding="utf-8"),
                                 "Linsensuppe\n200 g Linsen\n1 Prise Salz\nAlles kochen.\n")
                self.assertTrue((self.zwischen / "bild-1.jpg").is_file())

    def test_folgt_verweisen_innerhalb_der_rezeptdaten(self):
        seite = Testseite(self)
        seite.liefere("/gross.png", png(1), "image/png")
        adresse = seite.liefere("/reis", """<script type="application/ld+json">
            {"@graph": [
              {"@type": "Recipe", "name": "Reis", "recipeIngredient": ["1 cup rice"],
               "recipeInstructions": "Rinse.\\nBoil.",
               "author": {"@id": "#pat"}, "image": {"@id": "#bild"}},
              {"@type": "Person", "@id": "#pat", "name": "Pat Example"},
              {"@type": "ImageObject", "@id": "#bild", "url": "/gross.png"}]}</script>""")

        lauf = self.hole(adresse)

        for zeile in ("author: Pat Example", "  Rinse.", "  Boil."):
            self.assertIn(zeile, lauf.stdout.splitlines(), lauf.stderr)
        self.assertEqual((self.zwischen / "bild-1.png").read_bytes(), png(1))

    def test_nennt_ein_bild_das_fehlt(self):
        seite, adresse = pfannkuchenseite(self)
        del seite.antworten["/img/schritt.png"]
        seite.liefere("/img/teller.webp", "<h1>Bitte anmelden</h1>")

        lauf = self.hole(adresse)

        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        self.assertRegex(lauf.stdout, r"Nicht geladen, 2 Bilder:")
        self.assertRegex(lauf.stdout, r"/img/schritt\.png: antwortet mit 404")
        self.assertRegex(lauf.stdout, r"/img/teller\.webp: kein Bild")

    def test_liest_den_zeichensatz_den_die_seite_nennt(self):
        rumpf = "<h1>Käsespätzle</h1><p>½ Zwiebel</p>"
        faelle = [
            ("im Kopf der Antwort", rumpf.encode("cp1252"), "text/html; charset=iso-8859-1"),
            ("in der Seite", b'<meta charset="windows-1252">' + rumpf.encode("cp1252"), "text/html"),
            ("nirgends", rumpf.encode("utf-8"), "text/html"),
        ]
        for fall, inhalt_, art in faelle:
            with self.subTest(fall):
                self.zwischen = leerer_ordner(self)
                adresse = Testseite(self).liefere("/spaetzle", inhalt_, art)

                lauf = self.hole(adresse)

                self.assertEqual(lauf.returncode, 0, lauf.stderr)
                self.assertEqual((self.zwischen / "seite.txt").read_text(encoding="utf-8"),
                                 "Käsespätzle\n½ Zwiebel\n")
                # Die Sicherungskopie öffnet ein Browser ohne die Antwort des Servers.
                self.assertIn(rumpf, (self.zwischen / "seite.html").read_text(encoding="utf-8-sig"))

    def test_ein_kaputtes_zeichen_verdirbt_nicht_die_ganze_seite(self):
        faelle = [
            ("UTF-8 mit abgeschnittenem Zeichen",
             '<meta charset="utf-8"><meta name="description" content="K'.encode() + b"\xc3"
             + '"><p>180 °C, ½ TL Öl</p>'.encode(), "text/html", "180 °C, ½ TL Öl\n"),
            # Browser lesen ISO-8859-1 als Windows-1252.
            ("Windows-1252 als ISO-8859-1", "<p>20–25 Minuten „Guten“ … 5 €</p>".encode("cp1252"),
             "text/html; charset=iso-8859-1", "20–25 Minuten „Guten“ … 5 €\n"),
        ]
        for fall, inhalt_, art, erwartet in faelle:
            with self.subTest(fall):
                self.zwischen = leerer_ordner(self)

                self.hole(Testseite(self).liefere("/oel", inhalt_, art))

                self.assertEqual((self.zwischen / "seite.txt").read_text(encoding="utf-8"), erwartet)

    def test_text_laeuft_nicht_zusammen(self):
        self.hole(Testseite(self).liefere("/mengen", """
            <p>1<sup>1</sup>/<sub>2</sub> cups</p><p>20 cm<sup>2</sup></p>
            <label>200 g Mehl</label><label>2 Eier</label>
            <p><span>200</span><span>g</span><span>Mehl</span><span>, gesiebt</span></p>"""))

        self.assertEqual((self.zwischen / "seite.txt").read_text(encoding="utf-8"),
                         "1 1/2 cups\n20 cm2\n200 g Mehl\n2 Eier\n200 g Mehl, gesiebt\n")

    def test_findet_bilder_die_erst_der_browser_nachlaedt(self):
        seite = Testseite(self)
        for nr in range(1, 6):
            seite.liefere(f"/{nr}.png", png(nr), "image/png")
        adresse = seite.liefere("/bilder", """
            <picture><source data-srcset="/x.png 300w, /1.png 1200w">
              <img src="data:image/gif;base64,R0lGOD" alt="Teig"></picture>
            <picture><source srcset="/2.png 1200w"><img src="/y.png"></picture>
            <img width="0" height="0" src="/3.png">
            <a href="/4.png"><img width="90" src="/klein.png" alt="Schritt 1"></a>
            <img srcset="/5.png" src="/5.png">
            <img width="16" src="/symbol.png"><img src="/herz.svg">""")

        lauf = self.hole(adresse)

        self.assertEqual([(self.zwischen / f"bild-{nr}.png").read_bytes() for nr in range(1, 6)],
                         [png(nr) for nr in range(1, 6)], lauf.stdout + lauf.stderr)
        self.assertNotIn("Nicht geladen", lauf.stdout)
        # Was gar nicht erst versucht wurde, steht wenigstens als Zahl da.
        self.assertIn("Übergangen: 2", lauf.stdout)

    def test_liest_schritte_auch_in_seltener_form(self):
        lauf = self.hole(Testseite(self).liefere("/schritte", """
            <script type="application/ld+json">{"@type": "Recipe", "name": "Brot",
            "recipeInstructions": [{"@type": "HowToStep", "text": ["Rühren.", "Backen."]},
            {"@type": "HowToStep", "description": "Abkühlen."}]}</script>"""))

        for zeile in ("  Rühren.", "  Backen.", "  Abkühlen."):
            self.assertIn(zeile, lauf.stdout.splitlines(), lauf.stderr)

    def test_eine_quelle_mit_kaputter_adresse_stoert_nicht(self):
        _, adresse = pfannkuchenseite(self)
        schreibe(self.wurzel / "quellen" / "qu-010002-beispielrezepte.md",
                 QUELLE_WEBSEITE.replace("https://rezepte.example.com", "http://[x"))

        lauf = self.hole(adresse)

        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        self.assertIn("Quelle: noch keine", lauf.stdout)

    def test_nimmt_keinen_zwischenordner_in_der_rezeptsammlung(self):
        _, adresse = pfannkuchenseite(self)
        self.zwischen = self.wurzel / "sicherungen" / "neu"

        lauf = self.hole(adresse)

        self.assertEqual(lauf.returncode, 2, lauf.stdout)
        self.assertFalse(self.zwischen.exists())

    def test_eine_schon_erfasste_adresse_bricht_ab_bevor_etwas_abgerufen_wird(self):
        # re-010002 trägt https://rezepte.example.com/coconut-rice. Die gibt
        # es nicht: Ein Abruf endete mit einem anderen Grund.
        for adresse in ("https://rezepte.example.com/coconut-rice",
                        "http://www.Rezepte.example.com/coconut-rice/?utm_source=x#zutaten"):
            with self.subTest(adresse):
                lauf = self.hole(adresse)

                self.assertEqual(lauf.returncode, 1, lauf.stdout + lauf.stderr)
                self.assertIn("schon erfasst", lauf.stderr)
                self.assertIn("re-010002", lauf.stderr)
                self.assertIn("Coconut Rice", lauf.stderr)
                self.assertFalse(self.zwischen.exists())

    def test_erkennt_die_erfasste_adresse_auch_hinter_einer_anderen(self):
        seite, adresse = pfannkuchenseite(self)
        schreibe(self.wurzel / "rezepte" / "re-010002-coconut-rice.md", REZEPT_WEBSEITE.replace(
            "https://rezepte.example.com/coconut-rice", adresse))
        kurz = seite.liefere("/kurz", "", status=302, Location="/fluffy-pancakes")
        druck = seite.liefere("/druck?id=7", PFANNKUCHEN.replace(
            "<title>", '<link rel="canonical" href="/fluffy-pancakes"><title>'))
        for fall, andere in (("Weiterleitung", kurz), ("Druckansicht", druck)):
            with self.subTest(fall):
                lauf = self.hole(andere)

                self.assertEqual(lauf.returncode, 1, lauf.stdout + lauf.stderr)
                self.assertIn("re-010002", lauf.stderr)
                self.assertFalse(self.zwischen.exists())

    def test_merkt_sich_die_adresse_die_die_seite_als_ihre_angibt(self):
        # Sonst käme das Rezept nach der Druckansicht ein zweites Mal herein.
        seite = Testseite(self)
        fremd = '<link rel="canonical" href="https://portal.example.com/pfannkuchen">'
        start = '<link rel="canonical" href="/">'
        eigen = '<link rel="canonical" href="/fluffy-pancakes?utm_medium=x">'
        for fall, verweis, erwartet in (("eigene", eigen, "/fluffy-pancakes"),
                                        ("andere Webseite", fremd, "/druck?id=7"),
                                        ("nur die Startseite", start, "/druck?id=7")):
            with self.subTest(fall):
                self.zwischen = leerer_ordner(self)
                lauf = self.hole(seite.liefere("/druck?id=7", PFANNKUCHEN.replace(
                    "<title>", verweis + "<title>")))

                self.assertIn(f"Adresse: {seite.wurzel}{erwartet}", lauf.stdout.splitlines(),
                              lauf.stderr)

    def test_vergleicht_auch_mit_einer_adresse_vor_einem_kommentar(self):
        schreibe(self.wurzel / "rezepte" / "re-010002-coconut-rice.md", REZEPT_WEBSEITE.replace(
            "/coconut-rice\n", "/coconut-rice  # vom Sommer\n"))

        lauf = self.hole("https://rezepte.example.com/coconut-rice?srsltid=abc&igshid=2")

        self.assertEqual(lauf.returncode, 1, lauf.stdout + lauf.stderr)

    def test_eine_andere_adresse_derselben_webseite_ist_kein_duplikat(self):
        seite = Testseite(self)
        schreibe(self.wurzel / "rezepte" / "re-010002-coconut-rice.md", REZEPT_WEBSEITE.replace(
            "https://rezepte.example.com/coconut-rice", seite.wurzel + "/rezept?id=1"))

        lauf = self.hole(seite.liefere("/rezept?id=2", PFANNKUCHEN))

        self.assertEqual(lauf.returncode, 0, lauf.stderr)

    def test_nennt_den_grund_wenn_die_seite_nicht_zu_holen_ist(self):
        seite = Testseite(self)
        faelle = [
            ("gesperrt", seite.liefere("/gesperrt", "nein", status=403), "403"),
            ("PDF", seite.liefere("/pdf", b"%PDF-1.7", "application/pdf"), "application/pdf"),
            ("Datei", Path(__file__).as_uri(), "http://"),
            ("Weiterleitung auf eine Datei",
             seite.liefere("/weg", "", status=302, Location=Path(__file__).as_uri()), "/weg"),
            ("kein Server", "http://127.0.0.1:1/rezept", "nicht erreichbar"),
            ("keine gültige Adresse", "http://[rezept", "http://[rezept"),
        ]
        for fall, adresse, meldung in faelle:
            with self.subTest(fall):
                lauf = self.hole(adresse)

                self.assertEqual(lauf.returncode, 2, lauf.stdout + lauf.stderr)
                self.assertIn(meldung, lauf.stderr)
                self.assertNotIn("Traceback", lauf.stderr)
                self.assertFalse(self.zwischen.exists())

    def test_nimmt_keinen_ordner_in_dem_schon_etwas_liegt(self):
        # Sonst mischten sich die Bilder zweier Seiten.
        _, adresse = pfannkuchenseite(self)
        schreibe(self.zwischen / "bild-1.jpg", "alt")

        lauf = self.hole(adresse)

        self.assertEqual(lauf.returncode, 2, lauf.stdout)
        self.assertEqual(inhalt(self.zwischen), {"bild-1.jpg": b"alt"})

    def test_eine_neuere_formatversion_bricht_ab(self):
        self.wurzel = rezeptsammlung(self, marker=dict(SAMMLUNG, formatversion=FORMATVERSION + 1))
        seite, adresse = pfannkuchenseite(self)

        lauf = self.hole(adresse)

        self.assertEqual(lauf.returncode, 2, lauf.stdout)
        self.assertIn("Plugin aktualisieren", lauf.stderr)
        self.assertEqual(seite.abrufe, [])


class Uebernehmen(unittest.TestCase):

    def setUp(self):
        self.wurzel = rezeptsammlung(self)
        self.zwischen = leerer_ordner(self) / "seite"
        _, self.adresse = pfannkuchenseite(self)
        lauf = fuehre_aus("webseite.py", "holen", "--adresse", self.adresse,
                          "--nach", self.zwischen, "--wurzel", self.wurzel)
        self.assertEqual(lauf.returncode, 0, lauf.stderr)

    def uebernimm(self, kennung: str, *bilder: str):
        return fuehre_aus("webseite.py", "uebernehmen", "--von", self.zwischen,
                          "--kennung", kennung, "--bilder", *bilder, "--wurzel", self.wurzel)

    def test_sichert_die_seite_und_die_gewaehlten_bilder_unter_der_kennung(self):
        lauf = self.uebernimm("re-010003", "3", "1")

        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        self.assertEqual(lauf.stdout.splitlines(), [
            f"adresse: {self.adresse}",
            "sicherung: sicherungen/re-010003.html",
            "bilder: [bilder/re-010003-1.webp, bilder/re-010003-2.jpg]",
        ])
        self.assertIn(PFANNKUCHEN, (self.wurzel / "sicherungen" / "re-010003.html")
                      .read_text(encoding="utf-8-sig"))
        self.assertEqual((self.wurzel / "bilder" / "re-010003-1.webp").read_bytes(), WEBP)
        self.assertEqual((self.wurzel / "bilder" / "re-010003-2.jpg").read_bytes(), JPEG)

    def test_die_ausgabe_ergibt_ein_rezept_das_die_pruefung_besteht(self):
        angaben = self.uebernimm("re-010003", "1", "2", "3").stdout
        schreibe(self.wurzel / "quellen" / "qu-010003.md",
                 QUELLE_WEBSEITE.replace("qu-010002", "qu-010003")
                 .replace("https://rezepte.example.com", self.adresse.rsplit("/", 1)[0]))
        text = REZEPT_WEBSEITE.replace("re-010002\n", "re-010003\n").replace("qu-010002", "qu-010003")
        zeilen = [z for z in text.splitlines()
                  if not z.startswith(("adresse:", "sicherung:", "bilder:"))]
        zeilen.insert(zeilen.index("portionen: 2"), angaben.rstrip())
        schreibe(self.wurzel / "rezepte" / "re-010003-pancakes.md", "\n".join(zeilen) + "\n")

        lauf = fuehre_aus("pruefen.py", "--wurzel", self.wurzel)

        self.assertEqual(lauf.returncode, 0, lauf.stdout + lauf.stderr)

    def test_ein_rezept_ohne_bild(self):
        lauf = self.uebernimm("re-010003")

        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        self.assertNotIn("bilder:", lauf.stdout)
        self.assertTrue((self.wurzel / "sicherungen" / "re-010003.html").is_file())

    def test_schreibt_nichts_wenn_etwas_nicht_stimmt(self):
        schreibe(self.wurzel / "bilder" / "re-010004-1.jpg", "von einem anderen Import")
        faelle = [
            ("Bild gibt es nicht", "re-010003", ["1", "4"], "4"),
            ("Bild doppelt", "re-010003", ["1", "1"], "zweimal"),
            ("Kennung einer Quelle", "qu-010003", ["1"], "qu-010003"),
            ("unbekannter Erfasser", "re-030001", ["1"], "03"),
            ("Rezept gibt es schon", "re-010002", ["1"], "re-010002"),
            ("Bild der Kennung gibt es schon", "re-010004", ["2"], "re-010004"),
        ]
        vorher = inhalt(self.wurzel)
        for fall, kennung, bilder, meldung in faelle:
            with self.subTest(fall):
                lauf = self.uebernimm(kennung, *bilder)

                self.assertEqual(lauf.returncode, 2, lauf.stdout + lauf.stderr)
                self.assertIn(meldung, lauf.stderr)
                self.assertNotIn("Traceback", lauf.stderr)
                self.assertEqual(inhalt(self.wurzel), vorher)

    def test_ein_ordner_ohne_vollstaendig_geholte_seite(self):
        vorher = inhalt(self.wurzel)
        for fehlt in ("bild-2.png", "seite.html", "seite.json"):
            with self.subTest(fehlt):
                (self.zwischen / fehlt).unlink()

                lauf = self.uebernimm("re-010003", "1", "2")

                self.assertEqual(lauf.returncode, 2, lauf.stdout + lauf.stderr)
                self.assertIn("holen", lauf.stderr)
                self.assertEqual(inhalt(self.wurzel), vorher)


if __name__ == "__main__":
    unittest.main()
