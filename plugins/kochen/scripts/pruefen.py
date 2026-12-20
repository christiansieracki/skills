#!/usr/bin/env python3
"""Prüft eine Rezeptsammlung oder einen Haushalt gegen das Datenmodell.

    <python> pruefen.py                       # Wurzel ab hier aufwärts suchen
    <python> pruefen.py --wurzel PFAD         # Wurzel vorgeben
    <python> pruefen.py rezepte/re-010001-curry.md   # nur diese Datei(en)

In einer Rezeptsammlung prüft es die Markerdatei, jedes Rezept unter
`rezepte/` und jede Quelle unter `quellen/`. In einem Haushalt prüft es die
Markerdatei. Jeder Verstoß steht in einer Zeile mit Datei und Feld:

    - rezepte/re-010001-curry.md: portionen: muss eine ganze Zahl ab 1 sein, steht da: 0

Mit genannten Dateien meldet es nur deren Verstöße; die übrige Sammlung liest
es trotzdem, um Verweise auf Quellen und Grundrezepte aufzulösen.

Rückgabe: 0 ohne Verstoß, 1 mit Verstößen, 2 wenn es nicht prüfen konnte,
etwa weil die Formatversion neuer ist, als das Plugin kennt. Es schreibt nie.
"""

from __future__ import annotations

import argparse
import datetime
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kochdaten import (  # noqa: E402
    AUFWAND, EIGEN, EINHEITEN, GERICHTARTEN, HAUSHALT_MARKER, QUELLE_PREFIX,
    QUELLENARTEN, REZEPT_PREFIX, SAMMLUNG_MARKER, WOCHE, Abbruch,
    FrontmatterFehler, kennung_am_dateinamen, konsole_vorbereiten,
    lies_frontmatter, lies_marker, pruefe_formatversion, pruefe_getrennt,
    suche_wurzel, zerlege_kennung,
)

REZEPT_FELDER = {
    "kennung", "titel", "sprache", "quelle", "seite", "adresse", "sicherung",
    "portionen", "bilder", "erfasser", "erfasst", "kueche", "gerichtart",
    "hauptzutaten", "aufwand", "zeit_aktiv", "zeit_gesamt", "schlagworte",
    "zutaten", "grundrezepte",
}
QUELLE_FELDER = {
    "kennung", "art", "titel", "autor", "verlag", "isbn", "sprache", "cover",
    "standort", "adresse", "erfasser", "erfasst",
}
ZUTAT_FELDER = {"de", "en", "menge", "einheit"}
SAMMLUNG_FELDER = {"formatversion", "name", "erfasser"}
HAUSHALT_FELDER = {"formatversion", "name", "personen", "mahlzeiten", "grundvorrat"}

SPRACHE = re.compile(r"[a-z]{2}")
NUMMER = re.compile(r"\d{2}")
DATUM = re.compile(r"\d{4}-\d{2}-\d{2}")
ADRESSE = re.compile(r"https?://\S+")
MAHLZEIT = re.compile(r"[a-z][a-z0-9-]*")

FEHLT = "fehlt"


def ganzzahl(wert) -> bool:
    return isinstance(wert, int) and not isinstance(wert, bool)


def zahl(wert) -> bool:
    return isinstance(wert, (int, float)) and not isinstance(wert, bool)


def text(wert) -> bool:
    return isinstance(wert, str) and bool(wert.strip())


def zeige(wert) -> str:
    return "leer" if wert in (None, "", []) else repr(wert) if isinstance(wert, str) else str(wert)


def anzahl(n: int, einzahl: str, mehrzahl: str) -> str:
    return f"{n} {einzahl if n == 1 else mehrzahl}"


def isbn_gueltig(isbn: str) -> bool:
    ziffern = re.sub(r"[\s-]", "", isbn).upper()
    if re.fullmatch(r"\d{13}", ziffern):
        return sum(int(z) * (1 if i % 2 == 0 else 3) for i, z in enumerate(ziffern)) % 10 == 0
    if re.fullmatch(r"\d{9}[\dX]", ziffern):
        werte = [10 if z == "X" else int(z) for z in ziffern]
        return sum((10 - i) * w for i, w in enumerate(werte)) % 11 == 0
    return False


# --------------------------------------------------------------------------
# Verstöße sammeln
# --------------------------------------------------------------------------

@dataclass
class Pruefung:
    wurzel: Path
    verstoesse: list[tuple[str, str, str]] = field(default_factory=list)

    def melde(self, datei: str, feld: str, meldung: str) -> None:
        self.verstoesse.append((datei, feld, meldung))

    def pflichttext(self, datei: str, daten: dict, feld: str, vorn: str = "") -> str | None:
        wert = daten.get(feld)
        if wert is None:
            self.melde(datei, vorn + feld, FEHLT)
        elif zahl(wert):
            self.melde(datei, vorn + feld, f"eine Zahl als Text gehört in Anführungszeichen: \"{wert}\"")
        elif not text(wert):
            self.melde(datei, vorn + feld, f"muss Text sein, steht da: {zeige(wert)}")
        else:
            return wert
        return None

    def kanntext(self, datei: str, daten: dict, feld: str) -> None:
        if feld in daten and not text(daten[feld]):
            self.melde(datei, feld, f"muss Text sein, steht da: {zeige(daten[feld])}")

    def ganze_zahl(self, datei: str, daten: dict, feld: str, pflicht: bool,
                   vorn: str = "") -> int | None:
        wert = daten.get(feld)
        if wert is None:
            if pflicht:
                self.melde(datei, vorn + feld, FEHLT)
        elif not ganzzahl(wert) or wert < 1:
            self.melde(datei, vorn + feld, f"muss eine ganze Zahl ab 1 sein, steht da: {zeige(wert)}")
        else:
            return wert
        return None

    def nur_bekannte(self, datei: str, daten: dict, erlaubt: set[str], vorn: str = "") -> None:
        for feld in daten:
            if feld not in erlaubt:
                self.melde(datei, vorn + feld, "kennt das Datenmodell nicht")

    def datei_da(self, datei: str, feld: str, pfad, ordner: str) -> None:
        """Ein Pfad relativ zur Wurzel, der unter `ordner` auf eine vorhandene Datei zeigt."""
        if not text(pfad):
            self.melde(datei, feld, f"muss ein Pfad sein, steht da: {zeige(pfad)}")
        elif Path(pfad).parts[:1] != (ordner,) or ".." in Path(pfad).parts:
            self.melde(datei, feld, f"{pfad} muss unter {ordner}/ liegen, etwa {ordner}/name")
        elif not (self.wurzel / pfad).is_file():
            self.melde(datei, feld, f"die Datei {pfad} gibt es nicht")

    def adresse(self, datei: str, fm: dict, pflicht_bei: str | None) -> None:
        """`adresse`, Pflicht mit der Erklaerung `pflicht_bei`, sonst wahlweise."""
        adresse = fm.get("adresse")
        if adresse is None:
            if pflicht_bei:
                self.melde(datei, "adresse", f"{FEHLT} {pflicht_bei}")
        elif not (isinstance(adresse, str) and ADRESSE.fullmatch(adresse)):
            self.melde(datei, "adresse", f"muss mit http:// oder https:// beginnen, "
                                         f"steht da: {zeige(adresse)}")


@dataclass
class Sammlung:
    """Was die Prüfung eines Rezepts über den Rest der Sammlung wissen muss."""
    erfasser: set[str]
    quellen: dict[str, dict]
    rezepte: set[str]


# --------------------------------------------------------------------------
# Rezept und Quelle
# --------------------------------------------------------------------------

def pruefe_kennung(p: Pruefung, datei: str, fm: dict, prefix: str) -> str | None:
    kennung = fm.get("kennung")
    name = Path(datei).name
    if kennung is None:
        p.melde(datei, "kennung", FEHLT)
    elif (zerlege_kennung(kennung) or ("",))[0] != prefix:
        p.melde(datei, "kennung", f"muss die Form {prefix}-010001 haben, steht da: {zeige(kennung)}")
    elif not (name == f"{kennung}.md" or name.startswith(f"{kennung}-")):
        p.melde(datei, "kennung", f"{kennung} passt nicht zum Dateinamen, der muss mit "
                                  f"{kennung}- beginnen")
    else:
        return kennung
    return None


def pruefe_erfassung(p: Pruefung, datei: str, fm: dict, kennung: str | None,
                     sammlung: Sammlung) -> None:
    erfasser = fm.get("erfasser")
    if erfasser is None:
        p.melde(datei, "erfasser", FEHLT)
    elif ganzzahl(erfasser):
        p.melde(datei, "erfasser", "die Nummer gehört in Anführungszeichen, sonst geht "
                                   f"die führende Null verloren: \"{erfasser:02d}\"")
    elif not isinstance(erfasser, str) or not NUMMER.fullmatch(erfasser):
        p.melde(datei, "erfasser", f"muss eine zweistellige Nummer sein, steht da: {zeige(erfasser)}")
    elif erfasser not in sammlung.erfasser:
        p.melde(datei, "erfasser", f"{erfasser} steht nicht unter erfasser in {SAMMLUNG_MARKER}")
    elif kennung and zerlege_kennung(kennung)[1] != erfasser:
        p.melde(datei, "erfasser", f"{erfasser} passt nicht zur Kennung {kennung}, "
                                   f"die trägt die Nummer {zerlege_kennung(kennung)[1]}")

    erfasst = fm.get("erfasst")
    if erfasst is None:
        p.melde(datei, "erfasst", FEHLT)
    elif not isinstance(erfasst, str) or not DATUM.fullmatch(erfasst) or not gueltiges_datum(erfasst):
        p.melde(datei, "erfasst", f"muss ein Datum der Form 2026-12-20 sein, steht da: {zeige(erfasst)}")


def gueltiges_datum(wert: str) -> bool:
    try:
        datetime.date.fromisoformat(wert)
    except ValueError:
        return False
    return True


def pruefe_sprache(p: Pruefung, datei: str, fm: dict, pflicht: bool) -> None:
    sprache = fm.get("sprache")
    if sprache is None:
        if pflicht:
            p.melde(datei, "sprache", FEHLT)
    elif not isinstance(sprache, str) or not SPRACHE.fullmatch(sprache):
        p.melde(datei, "sprache", f"muss ein Sprachkürzel wie de oder en sein, steht da: {zeige(sprache)}")


def pruefe_paare(p: Pruefung, datei: str, fm: dict, feld: str) -> None:
    """Eine Liste von Begriffen, jeder mit `de` und `en`, mindestens einer."""
    werte = fm.get(feld)
    if werte is None:
        p.melde(datei, feld, FEHLT)
        return
    if not isinstance(werte, list) or not werte:
        p.melde(datei, feld, "muss eine Liste mit mindestens einem Eintrag mit de und en sein")
        return
    for i, paar in enumerate(werte, start=1):
        stelle = f"{feld}[{i}]"
        if not isinstance(paar, dict):
            p.melde(datei, stelle, f"braucht de und en, steht da: {zeige(paar)}")
            continue
        p.nur_bekannte(datei, paar, {"de", "en"}, vorn=f"{stelle}.")
        for sprache in ("de", "en"):
            p.pflichttext(datei, paar, sprache, vorn=f"{stelle}.")


def pruefe_schlagworte(p: Pruefung, datei: str, fm: dict) -> None:
    schlagworte = fm.get("schlagworte")
    if schlagworte is None:
        p.melde(datei, "schlagworte", FEHLT)
        return
    if not isinstance(schlagworte, dict):
        p.melde(datei, "schlagworte", "braucht darunter de und en, je eine Liste")
        return
    p.nur_bekannte(datei, schlagworte, {"de", "en"}, vorn="schlagworte.")
    for sprache in ("de", "en"):
        stelle = f"schlagworte.{sprache}"
        liste = schlagworte.get(sprache)
        if liste is None:
            p.melde(datei, stelle, FEHLT)
        elif not isinstance(liste, list) or not liste or not all(text(w) for w in liste):
            p.melde(datei, stelle, f"muss eine Liste mit mindestens einem Schlagwort sein, "
                                   f"steht da: {zeige(liste)}")


def pruefe_zutaten(p: Pruefung, datei: str, fm: dict) -> None:
    zutaten = fm.get("zutaten")
    if zutaten is None:
        p.melde(datei, "zutaten", FEHLT)
        return
    if not isinstance(zutaten, list) or not zutaten:
        p.melde(datei, "zutaten", "muss eine Liste mit mindestens einer Zutat sein")
        return
    for i, zutat in enumerate(zutaten, start=1):
        stelle = f"zutaten[{i}]"
        if not isinstance(zutat, dict):
            p.melde(datei, stelle, f"braucht de und en, steht da: {zeige(zutat)}")
            continue
        p.nur_bekannte(datei, zutat, ZUTAT_FELDER, vorn=f"{stelle}.")
        for sprache in ("de", "en"):
            p.pflichttext(datei, zutat, sprache, vorn=f"{stelle}.")
        menge, einheit = zutat.get("menge"), zutat.get("einheit")
        if (menge is None) != (einheit is None):
            p.melde(datei, stelle, "menge und einheit stehen beide da oder beide nicht")
            continue
        if menge is not None and (not zahl(menge) or menge <= 0):
            p.melde(datei, f"{stelle}.menge", f"muss eine Zahl über 0 sein, steht da: {zeige(menge)}")
        if einheit is not None and einheit not in EINHEITEN:
            p.melde(datei, f"{stelle}.einheit", f"muss eine von {', '.join(EINHEITEN)} sein, "
                                                f"steht da: {zeige(einheit)}")


def pruefe_quellenangaben(p: Pruefung, datei: str, fm: dict, sammlung: Sammlung) -> None:
    """quelle, und je nach Art der Quelle seite oder adresse und sicherung."""
    quelle = fm.get("quelle")
    art = None
    if quelle is None:
        p.melde(datei, "quelle", FEHLT)
    elif quelle == EIGEN:
        art = EIGEN
    elif not isinstance(quelle, str) or quelle not in sammlung.quellen:
        p.melde(datei, "quelle", f"{zeige(quelle)} ist weder eine Quelle unter quellen/ noch {EIGEN}")
    else:
        art = sammlung.quellen[quelle].get("art")
    if art not in [*QUELLENARTEN, EIGEN]:
        return

    gefordert = {"buch": {"seite"}, "dokument": {"seite"},
                 "webseite": {"adresse", "sicherung"}, EIGEN: set()}[art]
    erklaerung = {"buch": "bei einem Buch", "dokument": "bei einem Dokument",
                  "webseite": "bei einer Webseite", EIGEN: f"bei quelle: {EIGEN}"}[art]
    for feld in ("seite", "adresse", "sicherung"):
        if feld in gefordert and fm.get(feld) is None:
            p.melde(datei, feld, f"{FEHLT} {erklaerung}")
        elif feld not in gefordert and feld in fm:
            p.melde(datei, feld, f"gehört nicht in ein Rezept {erklaerung}")
    seite = fm.get("seite")
    if "seite" in gefordert and seite is not None and not (
            (ganzzahl(seite) and seite > 0) or text(seite)):
        p.melde(datei, "seite", f"muss eine Seitenzahl sein, steht da: {zeige(seite)}")
    if "adresse" in gefordert and fm.get("adresse") is not None:
        p.adresse(datei, fm, pflicht_bei=None)
    if "sicherung" in gefordert and fm.get("sicherung") is not None:
        p.datei_da(datei, "sicherung", fm["sicherung"], "sicherungen")


def pruefe_rezept(p: Pruefung, datei: str, fm: dict, rumpf: str, sammlung: Sammlung) -> None:
    p.nur_bekannte(datei, fm, REZEPT_FELDER)
    kennung = pruefe_kennung(p, datei, fm, REZEPT_PREFIX)
    p.pflichttext(datei, fm, "titel")
    pruefe_sprache(p, datei, fm, pflicht=True)
    pruefe_quellenangaben(p, datei, fm, sammlung)
    p.ganze_zahl(datei, fm, "portionen", pflicht=True)

    bilder = fm.get("bilder")
    if bilder is not None:
        if not isinstance(bilder, list):
            p.melde(datei, "bilder", f"muss eine Liste sein, steht da: {zeige(bilder)}")
        else:
            for i, bild in enumerate(bilder, start=1):
                p.datei_da(datei, f"bilder[{i}]", bild, "bilder")

    pruefe_erfassung(p, datei, fm, kennung, sammlung)
    pruefe_paare(p, datei, fm, "kueche")

    gerichtart = fm.get("gerichtart")
    if gerichtart is None:
        p.melde(datei, "gerichtart", FEHLT)
    elif not isinstance(gerichtart, list) or not gerichtart:
        p.melde(datei, "gerichtart", "muss eine Liste mit mindestens einer Gerichtart sein")
    else:
        for wert in gerichtart:
            if wert not in GERICHTARTEN:
                p.melde(datei, "gerichtart", f"{zeige(wert)} gibt es nicht, erlaubt sind "
                                             f"{', '.join(GERICHTARTEN)}")

    pruefe_paare(p, datei, fm, "hauptzutaten")

    aufwand = fm.get("aufwand")
    if aufwand is None:
        p.melde(datei, "aufwand", FEHLT)
    elif aufwand not in AUFWAND:
        p.melde(datei, "aufwand", f"muss eines von {', '.join(AUFWAND)} sein, steht da: {zeige(aufwand)}")

    gesamt = p.ganze_zahl(datei, fm, "zeit_gesamt", pflicht=True)
    aktiv = p.ganze_zahl(datei, fm, "zeit_aktiv", pflicht=False)
    if gesamt and aktiv and aktiv > gesamt:
        p.melde(datei, "zeit_aktiv", f"{aktiv} Minuten sind mehr als zeit_gesamt mit {gesamt}")

    pruefe_schlagworte(p, datei, fm)
    pruefe_zutaten(p, datei, fm)

    grundrezepte = fm.get("grundrezepte")
    if grundrezepte is not None:
        if not isinstance(grundrezepte, list):
            p.melde(datei, "grundrezepte", f"muss eine Liste sein, steht da: {zeige(grundrezepte)}")
        else:
            for i, verweis in enumerate(grundrezepte, start=1):
                if verweis == kennung:
                    p.melde(datei, f"grundrezepte[{i}]", "ein Rezept verweist nicht auf sich selbst")
                elif verweis not in sammlung.rezepte:
                    p.melde(datei, f"grundrezepte[{i}]", f"ein Rezept {zeige(verweis)} gibt es nicht")

    if not rumpf.strip():
        p.melde(datei, "Rezepttext", "fehlt unter dem Frontmatter")


def pruefe_quelle(p: Pruefung, datei: str, fm: dict, sammlung: Sammlung) -> None:
    p.nur_bekannte(datei, fm, QUELLE_FELDER)
    kennung = pruefe_kennung(p, datei, fm, QUELLE_PREFIX)
    art = fm.get("art")
    if art is None:
        p.melde(datei, "art", FEHLT)
    elif art not in QUELLENARTEN:
        p.melde(datei, "art", f"muss eine von {', '.join(QUELLENARTEN)} sein, steht da: {zeige(art)}")
        art = None
    p.pflichttext(datei, fm, "titel")
    if art == "buch":
        p.pflichttext(datei, fm, "autor")
    else:
        p.kanntext(datei, fm, "autor")

    nicht_bei = {"verlag": {"webseite"}, "isbn": {"webseite", "dokument"},
                 "standort": {"webseite"}, "adresse": {"buch"}}
    for feld, arten in nicht_bei.items():
        if art in arten and feld in fm:
            p.melde(datei, feld, f"gehört nicht in eine Quelle der Art {art}")
        elif feld in ("verlag", "standort"):
            p.kanntext(datei, fm, feld)

    isbn = fm.get("isbn")
    if isbn is not None and art not in nicht_bei["isbn"]:
        if not isinstance(isbn, str):
            p.melde(datei, "isbn", f"gehört in Anführungszeichen: \"{isbn}\"")
        elif not isbn_gueltig(isbn):
            p.melde(datei, "isbn", f"{isbn} ist keine gültige ISBN, die Prüfziffer stimmt nicht")

    if art not in nicht_bei["adresse"]:
        p.adresse(datei, fm, pflicht_bei="bei einer Webseite" if art == "webseite" else None)

    pruefe_sprache(p, datei, fm, pflicht=False)
    if "cover" in fm:
        p.datei_da(datei, "cover", fm["cover"], "bilder")
    pruefe_erfassung(p, datei, fm, kennung, sammlung)


# --------------------------------------------------------------------------
# Markerdateien
# --------------------------------------------------------------------------

def pruefe_formatversion_feld(p: Pruefung, datei: str, daten: dict) -> None:
    version = daten.get("formatversion")
    if version is None:
        p.melde(datei, "formatversion", FEHLT)
    elif not ganzzahl(version) or version < 1:
        p.melde(datei, "formatversion", f"muss eine ganze Zahl ab 1 sein, steht da: {zeige(version)}")


def eintraege(p: Pruefung, datei: str, daten: dict, feld: str, felder: set[str],
              mindestens_einer: bool) -> list[tuple[str, dict]]:
    """Die Einträge einer Liste von Objekten, je mit ihrer Stelle wie `personen[2]`."""
    werte = daten.get(feld)
    if werte is None:
        p.melde(datei, feld, FEHLT)
        return []
    if not isinstance(werte, list) or (mindestens_einer and not werte):
        p.melde(datei, feld, "muss eine Liste mit mindestens einem Eintrag sein"
                if mindestens_einer else "muss eine Liste sein")
        return []
    ergebnis = []
    for i, eintrag in enumerate(werte, start=1):
        stelle = f"{feld}[{i}]"
        if not isinstance(eintrag, dict):
            p.melde(datei, stelle, f"muss ein Objekt sein, steht da: {zeige(eintrag)}")
            continue
        p.nur_bekannte(datei, eintrag, felder, vorn=f"{stelle}.")
        ergebnis.append((stelle, eintrag))
    return ergebnis


def einmalig(p: Pruefung, datei: str, stelle: str, wert, gesehen: dict, was: str) -> None:
    if wert in gesehen:
        p.melde(datei, stelle, f"{was} {zeige(wert)} steht schon unter {gesehen[wert]}")
    else:
        gesehen[wert] = stelle.rsplit(".", 1)[0]


def pruefe_sammlung_marker(p: Pruefung, daten: dict) -> set[str]:
    """Prüft rezeptsammlung.json und gibt die gültigen Erfassernummern zurück."""
    datei = SAMMLUNG_MARKER
    p.nur_bekannte(datei, daten, SAMMLUNG_FELDER)
    pruefe_formatversion_feld(p, datei, daten)
    p.pflichttext(datei, daten, "name")
    nummern: dict = {}
    namen: dict = {}
    for stelle, erfasser in eintraege(p, datei, daten, "erfasser", {"name", "nummer"}, False):
        name = p.pflichttext(datei, erfasser, "name", vorn=f"{stelle}.")
        if name is not None:
            einmalig(p, datei, f"{stelle}.name", name, namen, "Der Name")
        nummer = erfasser.get("nummer")
        if nummer is None:
            p.melde(datei, f"{stelle}.nummer", FEHLT)
        elif not isinstance(nummer, str) or not NUMMER.fullmatch(nummer):
            p.melde(datei, f"{stelle}.nummer", f"muss eine zweistellige Nummer als Text sein, "
                                               f"etwa \"01\", steht da: {zeige(nummer)}")
        else:
            einmalig(p, datei, f"{stelle}.nummer", nummer, nummern, "Die Nummer")
    return set(nummern)


def pruefe_haushalt_marker(p: Pruefung, daten: dict) -> None:
    datei = HAUSHALT_MARKER
    p.nur_bekannte(datei, daten, HAUSHALT_FELDER)
    pruefe_formatversion_feld(p, datei, daten)
    p.pflichttext(datei, daten, "name")

    namen: dict = {}
    konten: dict = {}
    for stelle, person in eintraege(p, datei, daten, "personen", {"name", "konto"}, True):
        name = p.pflichttext(datei, person, "name", vorn=f"{stelle}.")
        if name is not None:
            einmalig(p, datei, f"{stelle}.name", name, namen, "Der Name")
        konto = person.get("konto")
        if konto is not None:
            if not text(konto):
                p.melde(datei, f"{stelle}.konto", "muss das Microsoft-Konto sein oder null für "
                                                  f"eine Person ohne Konto, steht da: {zeige(konto)}")
            else:
                einmalig(p, datei, f"{stelle}.konto", konto, konten, "Das Konto")

    kennungen: dict = {}
    for stelle, mahlzeit in eintraege(p, datei, daten, "mahlzeiten",
                                      {"kennung", "name", "personen", "tage"}, True):
        kennung = mahlzeit.get("kennung")
        if kennung is None:
            p.melde(datei, f"{stelle}.kennung", FEHLT)
        elif not isinstance(kennung, str) or not MAHLZEIT.fullmatch(kennung):
            p.melde(datei, f"{stelle}.kennung", "muss klein geschrieben sein, ohne Leerzeichen, "
                                                f"etwa abend, steht da: {zeige(kennung)}")
        else:
            einmalig(p, datei, f"{stelle}.kennung", kennung, kennungen, "Die Mahlzeit")
        p.pflichttext(datei, mahlzeit, "name", vorn=f"{stelle}.")
        p.ganze_zahl(datei, mahlzeit, "personen", pflicht=True, vorn=f"{stelle}.")
        tage = mahlzeit.get("tage")
        if tage is None:
            p.melde(datei, f"{stelle}.tage", FEHLT)
        elif (not isinstance(tage, list) or not tage or any(t not in WOCHE for t in tage)
              or len(set(tage)) != len(tage)):
            p.melde(datei, f"{stelle}.tage", f"muss eine Liste von Tagen aus {', '.join(WOCHE)} "
                                             f"sein, jeder höchstens einmal, steht da: {zeige(tage)}")

    grundvorrat = daten.get("grundvorrat")
    if grundvorrat is None:
        p.melde(datei, "grundvorrat", FEHLT)
    elif not isinstance(grundvorrat, list):
        p.melde(datei, "grundvorrat", f"muss eine Liste sein, steht da: {zeige(grundvorrat)}")
    else:
        gesehen: dict = {}
        for i, zutat in enumerate(grundvorrat, start=1):
            if not text(zutat):
                p.melde(datei, f"grundvorrat[{i}]", f"muss Text sein, steht da: {zeige(zutat)}")
            else:
                einmalig(p, datei, f"grundvorrat[{i}]", zutat, gesehen, "Die Zutat")


# --------------------------------------------------------------------------
# Ablauf
# --------------------------------------------------------------------------

def lies_dateien(p: Pruefung, ordner: str) -> dict[str, tuple[dict, str] | None]:
    """Jede .md-Datei unter `ordner`, gelesen; None für eine, deren Frontmatter nicht lesbar ist."""
    ergebnis: dict[str, tuple[dict, str] | None] = {}
    for pfad in sorted((p.wurzel / ordner).glob("*.md")):
        datei = pfad.relative_to(p.wurzel).as_posix()
        try:
            ergebnis[datei] = lies_frontmatter(pfad.read_text(encoding="utf-8"))
        except UnicodeDecodeError:
            p.melde(datei, "Datei", "ist nicht in UTF-8 gespeichert")
            ergebnis[datei] = None
        except FrontmatterFehler as fehler:
            stelle = f"Zeile {fehler.zeile}" if fehler.zeile else "Frontmatter"
            p.melde(datei, stelle, fehler.meldung)
            ergebnis[datei] = None
    return ergebnis


def kennungen(dateien: dict[str, tuple[dict, str] | None]) -> dict[str, dict]:
    """Jede Kennung, unter der eine Datei zu finden ist: aus dem Frontmatter und aus dem Namen.

    Aus dem Namen auch, damit ein Fehler in einer Datei nicht als zweiter
    Verstoß bei jedem Rezept auftaucht, das auf sie verweist.
    """
    ergebnis: dict[str, dict] = {}
    for datei, gelesen in dateien.items():
        fm = gelesen[0] if gelesen else {}
        am_namen = kennung_am_dateinamen(Path(datei).name)
        if am_namen:
            ergebnis.setdefault(am_namen, fm)
        if isinstance(fm.get("kennung"), str):
            ergebnis.setdefault(fm["kennung"], fm)
    return ergebnis


def melde_doppelte(p: Pruefung, dateien: dict[str, tuple[dict, str] | None]) -> None:
    gesehen: dict[str, str] = {}
    for datei, gelesen in dateien.items():
        kennung = gelesen[0].get("kennung") if gelesen else None
        if not isinstance(kennung, str):
            continue
        if kennung in gesehen:
            p.melde(datei, "kennung", f"{kennung} trägt schon {gesehen[kennung]}")
        else:
            gesehen[kennung] = datei


def pruefe_sammlung(p: Pruefung, marker: dict, nur: set[str] | None) -> tuple[int, int]:
    erfasser = pruefe_sammlung_marker(p, marker)
    quellen = lies_dateien(p, "quellen")
    rezepte = lies_dateien(p, "rezepte")
    sammlung = Sammlung(erfasser=erfasser, quellen=kennungen(quellen),
                        rezepte=set(kennungen(rezepte)))
    melde_doppelte(p, quellen)
    melde_doppelte(p, rezepte)
    for datei, gelesen in quellen.items():
        if gelesen:
            pruefe_quelle(p, datei, gelesen[0], sammlung)
    for datei, gelesen in rezepte.items():
        if gelesen:
            pruefe_rezept(p, datei, gelesen[0], gelesen[1], sammlung)
    if nur is not None:
        p.verstoesse = [v for v in p.verstoesse if v[0] in nur]
    return len(rezepte), len(quellen)


def main() -> int:
    konsole_vorbereiten()
    ap = argparse.ArgumentParser(description="Rezeptsammlung oder Haushalt gegen das Datenmodell prüfen")
    ap.add_argument("--wurzel", type=Path, default=None)
    ap.add_argument("dateien", nargs="*", type=Path,
                    help="nur diese Rezepte oder Quellen prüfen")
    a = ap.parse_args()

    if a.wurzel is not None:
        wurzel = a.wurzel.expanduser().resolve()
        if not ((wurzel / SAMMLUNG_MARKER).is_file() or (wurzel / HAUSHALT_MARKER).is_file()):
            print(f"In {wurzel} liegt weder {SAMMLUNG_MARKER} noch {HAUSHALT_MARKER}.",
                  file=sys.stderr)
            return 2
    else:
        start = a.dateien[0].resolve().parent if a.dateien else Path.cwd()
        wurzel = suche_wurzel(SAMMLUNG_MARKER, HAUSHALT_MARKER, start=start)
        if wurzel is None:
            print(f"Keine {SAMMLUNG_MARKER} und keine {HAUSHALT_MARKER} gefunden. Das Skript "
                  f"in der Rezeptsammlung oder im Haushalt starten oder den Pfad mit --wurzel "
                  f"angeben.", file=sys.stderr)
            return 2

    nur = None
    if a.dateien:
        nur = set()
        for pfad in a.dateien:
            # Mit --wurzel gilt ein relativer Pfad ab der Wurzel, wie
            # pruefen.py ihn auch ausgibt.
            if a.wurzel is not None and not pfad.is_absolute():
                pfad = wurzel / pfad
            pfad = pfad.resolve()
            try:
                datei = pfad.relative_to(wurzel).as_posix()
            except ValueError:
                print(f"{pfad} liegt nicht in {wurzel}.", file=sys.stderr)
                return 2
            if Path(datei).parent.as_posix() not in ("rezepte", "quellen") or pfad.suffix != ".md":
                print(f"{datei} ist weder ein Rezept unter rezepte/ noch eine Quelle unter "
                      f"quellen/.", file=sys.stderr)
                return 2
            nur.add(datei)

    p = Pruefung(wurzel)
    try:
        pruefe_getrennt(wurzel)
        if (wurzel / SAMMLUNG_MARKER).is_file():
            marker = lies_marker(wurzel / SAMMLUNG_MARKER)
            pruefe_formatversion(marker, wurzel / SAMMLUNG_MARKER, schreiben=False)
            anzahl_rezepte, anzahl_quellen = pruefe_sammlung(p, marker, nur)
            print(f"Rezeptsammlung: {wurzel}")
            print(f"Geprüft: {anzahl(anzahl_rezepte, 'Rezept', 'Rezepte')}, "
                  f"{anzahl(anzahl_quellen, 'Quelle', 'Quellen')}")
        if (wurzel / HAUSHALT_MARKER).is_file():
            if nur is not None:
                print(f"{HAUSHALT_MARKER}: In einem Haushalt gibt es keine Rezepte oder Quellen "
                      f"zu prüfen.", file=sys.stderr)
                return 2
            marker = lies_marker(wurzel / HAUSHALT_MARKER)
            pruefe_formatversion(marker, wurzel / HAUSHALT_MARKER, schreiben=False)
            pruefe_haushalt_marker(p, marker)
            print(f"Haushalt: {wurzel}")
    except Abbruch as grund:
        print(grund, file=sys.stderr)
        return 2

    if not p.verstoesse:
        print("\nKeine Verstöße.")
        return 0
    print(f"\n{anzahl(len(p.verstoesse), 'Verstoß', 'Verstöße')}:")
    for datei, feld, meldung in p.verstoesse:
        print(f"  - {datei}: {feld}: {meldung}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
