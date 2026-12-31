"""Prüft `fotos.py` mit erfundenen Buchseiten.

    <python> -m unittest discover -s plugins/kochen/tests

Die Fotos entstehen zur Laufzeit: eine weiße Seite mit einer farbigen Fläche,
wo im Buch das Bild des Gerichts wäre. So steht die Bedingung eines Tests als
Code da, und im Repo liegt kein Binärmaterial. Wo Pillow oder pillow-heif
fehlt, werden die Tests übersprungen, die es brauchen.
"""

from __future__ import annotations

import unittest
from pathlib import Path

from arbeitsordner import (
    FORMATVERSION, QUELLE_BUCH, REZEPT_BUCH, SAMMLUNG, blende_aus, fuehre_aus, inhalt,
    leerer_ordner, rezeptsammlung, schreibe,
)

try:
    from PIL import Image, ImageDraw
except ImportError:  # pragma: no cover - hängt am Rechner, nicht am Code
    Image = None
try:
    import pillow_heif
except ImportError:  # pragma: no cover - hängt am Rechner, nicht am Code
    pillow_heif = None

BRAUCHT_PILLOW = unittest.skipUnless(Image, "Pillow ist nicht installiert")
BRAUCHT_HEIF = unittest.skipUnless(Image and pillow_heif, "pillow-heif ist nicht installiert")

GRUEN = (20, 160, 60)
# Links, oben, rechts, unten in Prozent der aufrechten Seite.
GERICHT = (10, 60, 40, 90)

ORIENTIERUNG = 0x0112
GPS = 0x8825


def lege_foto_an(pfad: Path, breite: int, hoehe: int, orientierung: int = 1) -> Path:
    """Eine aufrechte Seite von breite × hoehe mit einer grünen Fläche in GERICHT.

    Mit Orientierung 6 liegt sie wie auf dem Handy: quer gespeichert, mit dem
    Vermerk im EXIF, sie zum Ansehen um 90 Grad zu drehen.
    """
    seite = Image.new("RGB", (breite, hoehe), "white")
    links, oben, rechts, unten = GERICHT
    ImageDraw.Draw(seite).rectangle(
        (links * breite // 100, oben * hoehe // 100,
         rechts * breite // 100 - 1, unten * hoehe // 100 - 1), fill=GRUEN)
    if orientierung == 6:
        seite = seite.transpose(Image.Transpose.ROTATE_90)
    exif = Image.Exif()
    exif[ORIENTIERUNG] = orientierung
    exif.get_ifd(GPS)[1] = "N"
    if pfad.suffix.lower() == ".heic":
        pillow_heif.register_heif_opener()
    # Als Bytes: Nur dann schreibt pillow-heif die Drehung auch in das HEIC
    # selbst, wie ein iPhone.
    seite.save(pfad, exif=exif.tobytes())
    return pfad


def ist_gruen(farbe: tuple[int, int, int]) -> bool:
    return all(abs(a - b) < 30 for a, b in zip(farbe, GRUEN))


class FotosTest(unittest.TestCase):

    def setUp(self):
        self.wurzel = rezeptsammlung(self)
        self.handy = leerer_ordner(self)
        self.zwischen = leerer_ordner(self) / "buch"

    def bereite_auf(self, *fotos: Path, drehen: tuple[int, ...] = (), ohne: Path | None = None):
        return fuehre_aus("fotos.py", "aufbereiten", *fotos, "--nach", self.zwischen,
                          *(["--drehen", *map(str, drehen)] if drehen else []),
                          "--wurzel", self.wurzel, ohne=ohne)

    def lege_quer_ohne_vermerk(self, name: str = "quer.jpg") -> Path:
        """Wer das Handy flach über das Buch hält, bekommt manchmal eine Seite, die
        quer liegt, ohne dass das EXIF es sagt. Diese hier steht nach 270 Grad auf."""
        foto = lege_foto_an(self.handy / name, 600, 800)
        with Image.open(foto) as aufrecht:
            quer = aufrecht.transpose(Image.Transpose.ROTATE_270)
        quer.save(foto)
        return foto

    def pruefe_abbruch(self, lauf, meldung: str):
        self.assertEqual(lauf.returncode, 2, lauf.stdout + lauf.stderr)
        self.assertIn(meldung, lauf.stderr)
        self.assertNotIn("Traceback", lauf.stderr)


class Aufbereiten(FotosTest):

    @BRAUCHT_PILLOW
    def test_macht_aus_zwei_fotos_zwei_aufrechte_lesbare_seiten(self):
        quer = lege_foto_an(self.handy / "IMG_2.jpg", 2250, 3000, orientierung=6)
        klein = lege_foto_an(self.handy / "IMG_1.png", 600, 800)
        vorher = inhalt(self.handy)

        lauf = self.bereite_auf(quer, klein)

        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        self.assertEqual(sorted(inhalt(self.zwischen)), ["seite-1.jpg", "seite-2.jpg"])
        for name, groesse in (("seite-1.jpg", (1500, 2000)), ("seite-2.jpg", (600, 800))):
            with Image.open(self.zwischen / name) as seite:
                self.assertEqual((seite.format, seite.size), ("JPEG", groesse))
                self.assertTrue(ist_gruen(seite.getpixel((seite.width // 4, seite.height * 3 // 4))))
                # Auch nicht, wo das Foto entstand.
                self.assertEqual(dict(seite.getexif()), {})
            self.assertIn(name, lauf.stdout)
        self.assertEqual(inhalt(self.handy), vorher)

    @BRAUCHT_HEIF
    def test_ein_heic_vom_iphone(self):
        foto = lege_foto_an(self.handy / "IMG_0001.HEIC", 600, 800, orientierung=6)

        lauf = self.bereite_auf(foto)

        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        with Image.open(self.zwischen / "seite-1.jpg") as seite:
            self.assertEqual((seite.format, seite.size), ("JPEG", (600, 800)))
            self.assertTrue(ist_gruen(seite.getpixel((150, 600))))

    @BRAUCHT_PILLOW
    def test_ohne_pillow_heif_nennt_es_den_befehl_zum_installieren(self):
        jpeg = lege_foto_an(self.handy / "IMG_1.jpg", 600, 800)
        heic = self.handy / "IMG_2.heic"
        heic.write_bytes(b"\0\0\0\x18ftypheic")

        lauf = self.bereite_auf(jpeg, heic, ohne=blende_aus(self, "pillow_heif"))

        self.pruefe_abbruch(lauf, "-m pip install pillow-heif")
        self.assertIn("IMG_2.heic", lauf.stderr)
        self.assertFalse(self.zwischen.exists())

    def test_ohne_pillow_nennt_es_den_befehl_zum_installieren(self):
        foto = self.handy / "IMG_1.jpg"
        foto.write_bytes(b"\xff\xd8\xff\xd9")

        lauf = self.bereite_auf(foto, ohne=blende_aus(self, "PIL"))

        self.pruefe_abbruch(lauf, "-m pip install Pillow")
        self.assertFalse(self.zwischen.exists())

    @BRAUCHT_PILLOW
    def test_ein_foto_das_sich_nicht_oeffnen_laesst(self):
        gut = lege_foto_an(self.handy / "gut.jpg", 600, 800)
        kaputt = self.handy / "kaputt.jpg"
        kaputt.write_bytes(b"kein Bild")
        # Hinter dem Kopf eines PNG steht Unsinn.
        defekt = self.handy / "defekt.png"
        Image.new("RGB", (60, 80)).save(defekt)
        defekt.write_bytes(defekt.read_bytes()[:33] + b"\0\0\0\x04\1\2\3\4" + bytes(40))
        for foto in (kaputt, defekt, self.handy / "fehlt.jpg"):
            with self.subTest(foto.name):
                lauf = self.bereite_auf(gut, foto)

                self.pruefe_abbruch(lauf, foto.name)
                self.assertFalse(self.zwischen.exists())

    @BRAUCHT_PILLOW
    def test_nur_in_einen_neuen_ordner_ausserhalb_der_rezeptsammlung(self):
        foto = lege_foto_an(self.handy / "IMG_1.jpg", 600, 800)
        vorher = inhalt(self.wurzel)
        for ziel in (self.handy, self.wurzel / "neu"):
            with self.subTest(ziel.name):
                self.zwischen = ziel

                self.pruefe_abbruch(self.bereite_auf(foto), str(ziel))
        self.assertEqual(inhalt(self.wurzel), vorher)

    @BRAUCHT_PILLOW
    def test_eine_neuere_formatversion(self):
        self.wurzel = rezeptsammlung(self, marker=dict(SAMMLUNG, formatversion=FORMATVERSION + 1))

        lauf = self.bereite_auf(lege_foto_an(self.handy / "IMG_1.jpg", 600, 800))

        self.pruefe_abbruch(lauf, "Plugin aktualisieren")

    @BRAUCHT_PILLOW
    def test_dreht_je_foto_im_uhrzeigersinn(self):
        gerade = lege_foto_an(self.handy / "gerade.jpg", 600, 800)

        lauf = self.bereite_auf(self.lege_quer_ohne_vermerk(), gerade, drehen=(270, 0))

        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        for name in ("seite-1.jpg", "seite-2.jpg"):
            with Image.open(self.zwischen / name) as seite:
                self.assertEqual(seite.size, (600, 800))
                self.assertTrue(ist_gruen(seite.getpixel((150, 600))), name)

    @BRAUCHT_PILLOW
    def test_zu_jedem_foto_gehoert_eine_drehung(self):
        foto = lege_foto_an(self.handy / "IMG_1.jpg", 600, 800)

        self.pruefe_abbruch(self.bereite_auf(foto, foto, drehen=(270,)), "--drehen")

        self.assertFalse(self.zwischen.exists())

    @BRAUCHT_PILLOW
    def test_die_farben_vom_iphone_bleiben(self):
        # Ein iPhone speichert in einem größeren Farbraum und legt sein Profil bei.
        profil = b"ein erfundenes Farbprofil"
        foto = self.handy / "IMG_1.jpg"
        Image.new("RGB", (60, 80), GRUEN).save(foto, icc_profile=profil)

        lauf = self.bereite_auf(foto)

        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        with Image.open(self.zwischen / "seite-1.jpg") as seite:
            self.assertEqual(seite.info.get("icc_profile"), profil)


    @BRAUCHT_PILLOW
    def test_was_kein_gewoehnliches_foto_ist_behaelt_seine_farben(self):
        durchsichtig = Image.new("RGBA", (60, 80), (0, 0, 0, 0))
        durchsichtig.paste((*GRUEN, 255), (0, 40, 60, 80))
        for name, bild, oben in (
                ("scan.png", Image.new("I;16", (60, 80), 128 * 256), (128, 128, 128)),
                ("ausgeschnitten.png", durchsichtig, (255, 255, 255))):
            with self.subTest(name):
                bild.save(self.handy / name)
                self.zwischen = leerer_ordner(self)

                lauf = self.bereite_auf(self.handy / name)

                self.assertEqual(lauf.returncode, 0, lauf.stderr)
                with Image.open(self.zwischen / "seite-1.jpg") as seite:
                    farbe = seite.convert("RGB").getpixel((30, 10))
                self.assertTrue(all(abs(a - b) < 4 for a, b in zip(farbe, oben)), farbe)


class Ausschneiden(FotosTest):

    def setUp(self):
        super().setUp()
        self.zwischen.mkdir()
        self.ziel = self.zwischen / "bild-1.jpg"

    def schneide(self, foto: Path, *rechteck: int, drehen: int = 0, nach: Path | None = None):
        return fuehre_aus("fotos.py", "ausschneiden", foto, "--rechteck", *map(str, rechteck),
                          *(["--drehen", str(drehen)] if drehen else []),
                          "--nach", nach or self.ziel, "--wurzel", self.wurzel)

    @BRAUCHT_PILLOW
    def test_das_rechteck_meint_die_aufrechte_seite(self):
        for orientierung in (1, 6):
            with self.subTest(orientierung):
                foto = lege_foto_an(self.handy / "IMG_1.jpg", 1500, 2000, orientierung)
                vorher = foto.read_bytes()

                lauf = self.schneide(foto, *GERICHT)

                self.assertEqual(lauf.returncode, 0, lauf.stderr)
                self.assertIn("450 × 600", lauf.stdout)
                with Image.open(self.ziel) as bild:
                    self.assertEqual((bild.format, bild.size), ("JPEG", (450, 600)))
                    for ecke in ((8, 8), (441, 8), (8, 591), (441, 591)):
                        self.assertTrue(ist_gruen(bild.getpixel(ecke)), ecke)
                self.assertEqual(foto.read_bytes(), vorher)

    @BRAUCHT_PILLOW
    def test_das_rechteck_meint_die_gedrehte_seite(self):
        lauf = self.schneide(self.lege_quer_ohne_vermerk(), *GERICHT, drehen=270)

        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        with Image.open(self.ziel) as bild:
            self.assertEqual(bild.size, (180, 240))
            for ecke in ((8, 8), (171, 8), (8, 231), (171, 231)):
                self.assertTrue(ist_gruen(bild.getpixel(ecke)), ecke)

    @BRAUCHT_PILLOW
    def test_schneidet_aus_dem_foto_in_voller_aufloesung(self):
        foto = lege_foto_an(self.handy / "IMG_1.jpg", 4500, 6000)
        for rechteck, groesse in ((GERICHT, (1350, 1800)), ((0, 0, 100, 100), (1500, 2000))):
            with self.subTest(rechteck):
                lauf = self.schneide(foto, *rechteck)

                self.assertEqual(lauf.returncode, 0, lauf.stderr)
                with Image.open(self.ziel) as bild:
                    self.assertEqual(bild.size, groesse)

    @BRAUCHT_PILLOW
    def test_die_vorschau_zeigt_die_seite_mit_rahmen_neben_dem_ausschnitt(self):
        foto = lege_foto_an(self.handy / "IMG_1.jpg", 750, 1000)

        lauf = self.schneide(foto, 5, 50, 50, 95)

        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        self.assertIn("bild-1-vorschau.jpg", lauf.stdout)
        with Image.open(self.zwischen / "bild-1-vorschau.jpg") as vorschau:
            self.assertGreater(vorschau.width, 750 + 337)
            # Auf dem Rahmen links, daneben die Fläche, rechts davon der Ausschnitt.
            rot, gruen, blau = vorschau.getpixel((39, 700))
            self.assertTrue(rot > 180 and gruen < 90 and blau < 90, (rot, gruen, blau))
            self.assertTrue(ist_gruen(vorschau.getpixel((180, 750))))
            self.assertTrue(ist_gruen(vorschau.getpixel((vorschau.width - 200, 250))))

    @BRAUCHT_PILLOW
    def test_die_vorschau_ueberschreibt_nicht_das_foto(self):
        foto = lege_foto_an(self.zwischen / "bild-1-vorschau.jpg", 600, 800)
        vorher = inhalt(self.zwischen)

        self.pruefe_abbruch(self.schneide(foto, *GERICHT), "Foto")

        self.assertEqual(inhalt(self.zwischen), vorher)

    @BRAUCHT_PILLOW
    def test_ohne_vorschau_bleibt_auch_kein_ausschnitt(self):
        foto = lege_foto_an(self.handy / "IMG_1.jpg", 600, 800)
        (self.zwischen / "bild-1-vorschau.jpg").mkdir()

        self.pruefe_abbruch(self.schneide(foto, *GERICHT), "bild-1-vorschau.jpg")

        self.assertFalse(self.ziel.exists())

    @BRAUCHT_PILLOW
    def test_was_nicht_stimmt_schreibt_nichts(self):
        foto = lege_foto_an(self.handy / "IMG_1.jpg", 60, 80)
        self.ziel.write_bytes(b"der letzte Ausschnitt")
        faelle = [
            ("links nicht vor rechts", (40, 10, 40, 90), None, "links"),
            ("oben nicht vor unten", (10, 90, 40, 10), None, "oben"),
            ("über 100", (10, 10, 40, 101), None, "101"),
            ("kein .jpg", (10, 10, 40, 90), self.zwischen / "bild.png", ".jpg"),
            ("Ziel ist das Foto", (10, 10, 40, 90), foto, "Foto"),
            ("kein ganzer Pixel", (1, 10, 2, 90), None, "Pixel"),
            ("Ziel in der Sammlung", (10, 10, 40, 90), self.wurzel / "bilder" / "x.jpg",
             "Rezeptsammlung"),
        ]
        vorher = [inhalt(o) for o in (self.wurzel, self.handy, self.zwischen)]
        for fall, rechteck, nach, meldung in faelle:
            with self.subTest(fall):
                self.pruefe_abbruch(self.schneide(foto, *rechteck, nach=nach), meldung)
                self.assertEqual([inhalt(o) for o in (self.wurzel, self.handy, self.zwischen)],
                                 vorher)


class Uebernehmen(FotosTest):

    def setUp(self):
        super().setUp()
        self.zwischen.mkdir()
        self.bilder = []
        for nr in (1, 2):
            self.bilder.append(self.zwischen / f"bild-{nr}.jpg")
            self.bilder[-1].write_bytes(b"\xff\xd8\xff" + bytes([nr]))

    def uebernimm(self, kennung: str, *bilder: Path):
        return fuehre_aus("fotos.py", "uebernehmen", "--kennung", kennung, "--bilder", *bilder,
                          "--wurzel", self.wurzel)

    def test_ein_neues_buch_und_sein_rezept_ueber_zwei_seiten_bestehen_die_pruefung(self):
        cover = self.uebernimm("qu-010003", self.bilder[0])
        self.assertEqual((cover.returncode, cover.stdout),
                         (0, "cover: bilder/qu-010003-cover.jpg\n"), cover.stderr)
        bilder = self.uebernimm("re-010003", *reversed(self.bilder))
        self.assertEqual(
            (bilder.returncode, bilder.stdout),
            (0, "bilder: [bilder/re-010003-1.jpg, bilder/re-010003-2.jpg]\n"), bilder.stderr)
        self.assertEqual((self.wurzel / "bilder" / "re-010003-1.jpg").read_bytes(),
                         self.bilder[1].read_bytes())

        schreibe(self.wurzel / "quellen" / "qu-010003-suppenbuch.md", QUELLE_BUCH
                 .replace("qu-010001", "qu-010003").replace("Currybuch", "Suppenbuch")
                 .replace("9783161484100", "9780306406157")
                 .replace("standort:", cover.stdout + "standort:"))
        schreibe(self.wurzel / "rezepte" / "re-010003-suppe.md", REZEPT_BUCH
                 .replace("kennung: re-010001", "kennung: re-010003")
                 .replace("quelle: qu-010001", "quelle: qu-010003")
                 .replace("seite: 112\n", 'seite: "112-113"\n' + bilder.stdout))
        lauf = fuehre_aus("pruefen.py", "--wurzel", self.wurzel)
        self.assertEqual(lauf.returncode, 0, lauf.stdout + lauf.stderr)

        lauf = fuehre_aus("quelle.py", "buch", "--titel", "Suppenbuch", "--autor", "E. Beispiel",
                          "--isbn", "978-0-306-40615-7", "--seite", "113", "--rezept",
                          "Kichererbsencurry", "--wurzel", self.wurzel)
        self.assertEqual(lauf.returncode, 1, lauf.stdout)
        self.assertIn("re-010003", lauf.stderr)

    def test_schreibt_nichts_wenn_etwas_nicht_stimmt(self):
        schreibe(self.wurzel / "bilder" / "qu-010001-cover.jpg", "das Cover")
        heic = self.zwischen / "IMG_1.heic"
        heic.write_bytes(b"\0\0\0\x18ftypheic")
        gut = self.bilder[0]
        # Trüge den Ort der Aufnahme in die App.
        original = self.zwischen / "IMG_2.jpg"
        original.write_bytes(b"\xff\xd8\xff\xe1\x00\x20Exif\0\0MM")
        vorschau = self.zwischen / "bild-1-vorschau.jpg"
        vorschau.write_bytes(gut.read_bytes())
        faelle = [
            ("Vorschau statt Ausschnitt", "re-010003", [vorschau], "Vorschau"),
            ("Rezept gibt es schon", "re-010001", [gut], "re-010001"),
            ("Cover gibt es schon", "qu-010001", [gut], "qu-010001-cover.jpg"),
            ("zwei Cover", "qu-010003", self.bilder, "ein Bild"),
            ("keine Kennung", "suppe", [gut], "suppe"),
            ("unbekannter Erfasser", "re-030001", [gut], "03"),
            ("Bild gibt es nicht", "re-010003", [gut, self.zwischen / "weg.jpg"], "weg.jpg"),
            ("kein Ausschnitt", "re-010003", [gut, heic], "ausschneiden"),
            ("Foto statt Ausschnitt", "re-010003", [original], "ausschneiden"),
            ("Bild doppelt", "re-010003", [gut, gut], "zweimal"),
        ]
        vorher = inhalt(self.wurzel)
        for fall, kennung, bilder, meldung in faelle:
            with self.subTest(fall):
                self.pruefe_abbruch(self.uebernimm(kennung, *bilder), meldung)
                self.assertEqual(inhalt(self.wurzel), vorher)


if __name__ == "__main__":
    unittest.main()
