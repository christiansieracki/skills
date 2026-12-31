"""Gemeinsames für die Skripte des Koch-Plugins.

Maßgeblich ist `referenzen/DATENMODELL.md`. Was dort steht, prüft und schreibt
dieses Modul; weicht eines vom anderen ab, gilt das Datenmodell.

Nur Standardbibliothek: Die Skripte laufen auf jedem Rechner mit Python, ohne
dass ein Erfasser vorher etwas installiert. Die Ausnahme ist `fotos.py`.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from collections.abc import Iterator
from pathlib import Path

# Die Formatversion, die dieses Plugin lesen und schreiben kann. Trägt die
# Markerdatei eine höhere, schreibt kein Skript etwas in ihren Ordner.
FORMATVERSION = 1

SAMMLUNG_MARKER = "rezeptsammlung.json"

AKTUALISIEREN = "/plugin update kochen@christiansieracki-skills"

# --------------------------------------------------------------------------
# Kontrollierte Werte. Die Namen auf Deutsch und Englisch stehen in
# DATENMODELL.md, hier nur, was erlaubt ist, in der Reihenfolge der Tabelle.
# --------------------------------------------------------------------------

GERICHTARTEN = ["hauptgericht", "beilage", "vorspeise", "suppe", "salat", "dessert",
                "gebaeck", "fruehstueck", "snack", "getraenk", "grundrezept"]
AUFWAND = ["leicht", "mittel", "aufwendig"]
EINHEITEN = ["g", "ml", "stueck"]
QUELLENARTEN = ["buch", "webseite", "dokument"]

# Ein Rezept aus dem Kopf eines Erfassers hat keine Quelle im Ordner quellen/.
EIGEN = "eigen"

# --------------------------------------------------------------------------
# Kennung: Präfix, zwei Ziffern Erfassernummer, vier Ziffern laufend
# --------------------------------------------------------------------------

REZEPT_PREFIX = "re"
QUELLE_PREFIX = "qu"
KENNUNG = re.compile(rf"(?P<prefix>{REZEPT_PREFIX}|{QUELLE_PREFIX})-(?P<erfasser>\d{{2}})"
                     r"(?P<laufend>\d{4})")


def zerlege_kennung(text) -> tuple[str, str] | None:
    """(Präfix, Erfassernummer) einer gültigen Kennung, sonst None."""
    m = KENNUNG.fullmatch(text) if isinstance(text, str) else None
    return (m.group("prefix"), m.group("erfasser")) if m else None


def kennung_am_dateinamen(name: str) -> str | None:
    """Die Kennung, mit der ein Dateiname beginnt, oder None."""
    m = KENNUNG.match(name)
    return m.group(0) if m else None


# --------------------------------------------------------------------------
# Konsole
# --------------------------------------------------------------------------

def konsole_vorbereiten() -> None:
    """Stellt stdout und stderr auf UTF-8, auch auf Windows-Konsolen mit cp1252.

    Die Ausgabe enthält Umlaute und Rezepttitel in jeder Sprache. Ohne das
    stirbt ein Aufruf unter Windows sonst mit UnicodeEncodeError.
    """
    for strom in (sys.stdout, sys.stderr):
        try:
            strom.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


# --------------------------------------------------------------------------
# Wurzel und Markerdatei
# --------------------------------------------------------------------------

class Abbruch(Exception):
    """Ein Grund, nichts zu tun, im Klartext für den Erfasser."""


class SchonErfasst(Abbruch):
    """Die Adresse oder die Seite gehört zu einem Rezept, das es schon gibt."""


def suche_wurzel(start: Path | None = None) -> Path | None:
    """Sucht ab `start` aufwärts den nächsten Ordner mit der Markerdatei.

    Damit ist egal, wie der Ordner heißt und wo er auf dem Rechner liegt,
    solange die Markerdatei mitwandert.
    """
    p = (start or Path.cwd()).resolve()
    for kandidat in [p, *p.parents]:
        if (kandidat / SAMMLUNG_MARKER).is_file():
            return kandidat
    return None


def finde_sammlung(wurzel: Path | None, start: Path | None = None) -> Path:
    """Der Ordner der Rezeptsammlung: `wurzel` aus `--wurzel`, sonst ab `start` aufwärts.

    Bricht ab, wenn dort keine Markerdatei liegt.
    """
    if wurzel is not None:
        wurzel = wurzel.expanduser().resolve()
        if not (wurzel / SAMMLUNG_MARKER).is_file():
            raise Abbruch(f"In {wurzel} liegt keine {SAMMLUNG_MARKER}.")
        return wurzel
    gefunden = suche_wurzel(start)
    if gefunden is None:
        raise Abbruch(f"Keine {SAMMLUNG_MARKER} gefunden. Das Skript in der Rezeptsammlung "
                      f"starten oder den Pfad mit --wurzel angeben.")
    return gefunden


def datei_der_sammlung(wurzel: Path, pfad: Path, ab_wurzel: bool,
                       ordner: tuple[str, ...] = ("rezepte", "quellen")) -> str:
    """Eine auf der Kommandozeile genannte .md-Datei als Pfad ab der Wurzel.

    Mit `ab_wurzel` gilt ein relativer Pfad ab der Wurzel, wie die Skripte ihn
    auch ausgeben, sonst ab dem aktuellen Ordner. Bricht ab, wenn die Datei
    nicht unmittelbar in einem der `ordner` liegt.
    """
    pfad = (wurzel / pfad if ab_wurzel else pfad).resolve()
    try:
        datei = pfad.relative_to(wurzel)
    except ValueError:
        raise Abbruch(f"{pfad} liegt nicht in {wurzel}.") from None
    if datei.parent.as_posix() not in ordner or datei.suffix != ".md":
        erlaubt = {"rezepte": "ein Rezept unter rezepte/", "quellen": "eine Quelle unter quellen/"}
        raise Abbruch(f"{datei.as_posix()} ist nicht {' oder '.join(erlaubt[o] for o in ordner)}.")
    return datei.as_posix()


def lies_marker(pfad: Path) -> dict:
    """Liest die Markerdatei. Bricht ab, wenn sie kein JSON-Objekt ist."""
    try:
        daten = json.loads(pfad.read_text(encoding="utf-8"))
    except json.JSONDecodeError as fehler:
        raise Abbruch(
            f"{pfad.name} ist kein gültiges JSON (Zeile {fehler.lineno}, "
            f"Spalte {fehler.colno}: {fehler.msg})."
        ) from None
    except UnicodeDecodeError:
        raise Abbruch(f"{pfad.name} ist nicht in UTF-8 gespeichert.") from None
    if not isinstance(daten, dict):
        raise Abbruch(f"{pfad.name} muss ein JSON-Objekt sein, mit {{ am Anfang.")
    return daten


def pruefe_formatversion(daten: dict, pfad: Path, schreiben: bool) -> None:
    """Bricht ab, wenn die Markerdatei eine neuere Formatversion trägt.

    Wer schreiben will, bricht auch ab, wenn die Formatversion fehlt oder
    keine ganze Zahl ist: dann ist nicht zu sagen, ob sie neuer ist. Wer nur
    prüft, meldet das als Verstoß und prüft den Rest.
    """
    version = daten.get("formatversion")
    lesbar = isinstance(version, int) and not isinstance(version, bool) and version >= 1
    if schreiben and not lesbar:
        raise Abbruch(
            f"In {pfad} steht keine lesbare Formatversion, sondern "
            f"{json.dumps(version, ensure_ascii=False)}. Ohne sie ändert das Plugin "
            f"nichts an diesem Ordner. pruefen.py sagt, was an der Datei nicht stimmt."
        )
    if lesbar and version > FORMATVERSION:
        raise Abbruch(
            f"Die Rezeptsammlung in {pfad.parent} hat die Formatversion {version}. Dieses "
            f"Plugin kennt nur bis Formatversion {FORMATVERSION} und ändert "
            f"deshalb nichts daran.\nBitte zuerst das Plugin aktualisieren:\n"
            f"  {AKTUALISIEREN}"
        )


def erfasser_text(marker: dict) -> str:
    """Die eingetragenen Erfasser in einer Zeile: `01 Erna, 02 Paul`."""
    return ", ".join(f"{e['nummer']} {e['name']}" for e in marker["erfasser"]) or "noch niemand"


def schreibe_json(pfad: Path, daten: dict) -> None:
    pfad.write_text(json.dumps(daten, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")


# --------------------------------------------------------------------------
# Frontmatter
# --------------------------------------------------------------------------
#
# Rezepte und Quellen tragen ihr Frontmatter in YAML, damit Obsidian, ein
# Editor und die App es lesen können. Die Standardbibliothek kennt kein YAML,
# deshalb liest dieses Modul eine kleine Teilmenge davon, die das Datenmodell
# beschreibt: Felder mit einem Wert, eingerückte Felder darunter, Listen mit
# `- ` und Listen in eckigen Klammern. Was darüber hinausgeht, ist ein Verstoß
# mit Zeilennummer, nicht ein stilles Missverständnis: ein Wert, der in YAML
# etwas anderes bedeutet als hier, soll gar nicht erst durchgehen.

class FrontmatterFehler(Exception):
    def __init__(self, zeile: int | None, meldung: str):
        super().__init__(meldung)
        self.stelle = f"Zeile {zeile}" if zeile else "Frontmatter"
        self.meldung = meldung


_FELD = re.compile(r"(?P<feld>[a-z_][a-z0-9_]*):(?:\s+(?P<wert>.*))?$")
_GANZZAHL = re.compile(r"-?\d+")
_KOMMAZAHL = re.compile(r"-?\d+\.\d+")
# Zeichen, mit denen ein ungequoteter Wert in YAML etwas anderes bedeutet.
_SONDERZEICHEN = tuple("[]{}&*!|>%@`")


# Ein ungequoteter Wert, den YAML anders liest als Text: Wahrheitswerte und
# null in anderer Schreibung, `yes`/`no`/`on`/`off` aus YAML 1.1 und Zahlen
# mit Exponent, Vorzeichen, Unterstrich oder anderer Basis.
_MEHRDEUTIG = re.compile(
    r"(?i)(true|false|null|y|n|yes|no|on|off"
    r"|[-+]?\.(inf|nan)"
    r"|[-+]?(\d[\d_]*(\.[\d_]*)?|\.\d[\d_]*)(e[-+]?\d+)?"
    r"|0x[0-9a-f_]+|0o[0-7_]+|0b[01_]+)"
)


def _quote_ende(text: str, start: int) -> int:
    """Wo das Anführungszeichen schließt, das bei `start` öffnet; -1, wenn nirgends.

    In "…" maskiert ein Backslash das nächste Zeichen, in '…' steht '' für
    ein einzelnes Anführungszeichen.
    """
    zeichen, i = text[start], start + 1
    while i < len(text):
        z = text[i]
        if zeichen == '"' and z == "\\":
            i += 2
            continue
        if z == zeichen:
            if zeichen == "'" and text[i + 1:i + 2] == "'":
                i += 2
                continue
            return i
        i += 1
    return -1


def _kommentar_weg(text: str) -> str:
    """Schneidet einen Kommentar ab, der mit ` #` beginnt, außerhalb von Anführungszeichen."""
    i = 0
    while i < len(text):
        z = text[i]
        if z in "\"'" and (i == 0 or text[i - 1] in " [,"):
            ende = _quote_ende(text, i)
            if ende < 0:
                break
            i = ende + 1
            continue
        if z == "#" and (i == 0 or text[i - 1] in " \t"):
            return text[:i].rstrip()
        i += 1
    return text.rstrip()


def _gequotet(text: str, zeile: int) -> str:
    ende = _quote_ende(text, 0)
    if ende < 0:
        raise FrontmatterFehler(zeile, f"Anführungszeichen nicht geschlossen: {text}")
    if ende != len(text) - 1:
        raise FrontmatterFehler(zeile, f"Hinter dem schließenden Anführungszeichen steht "
                                       f"noch etwas: {text}")
    innen = text[1:-1]
    if text[0] == "'":
        return innen.replace("''", "'")
    ergebnis, i = [], 0
    while i < len(innen):
        z = innen[i]
        if z == "\\":
            folge = innen[i + 1]
            if folge not in "\"\\n":
                raise FrontmatterFehler(zeile, f"Unbekannte Folge \\{folge} in {text}")
            ergebnis.append("\n" if folge == "n" else folge)
            i += 2
            continue
        ergebnis.append(z)
        i += 1
    return "".join(ergebnis)


def _listenteile(innen: str, zeile: int) -> list[str]:
    teile, anfang, i = [], 0, 0
    while i < len(innen):
        z = innen[i]
        if z in "\"'" and not innen[anfang:i].strip():
            ende = _quote_ende(innen, i)
            if ende < 0:
                raise FrontmatterFehler(zeile, "Anführungszeichen in der Liste nicht geschlossen.")
            i = ende + 1
            continue
        if z == ",":
            teile.append(innen[anfang:i].strip())
            anfang = i + 1
        elif z in "[]{}":
            raise FrontmatterFehler(zeile, "Eine Liste in eckigen Klammern darf keine "
                                           "weitere Liste enthalten.")
        i += 1
    teile.append(innen[anfang:].strip())
    if any(not t for t in teile):
        raise FrontmatterFehler(zeile, "Leerer Eintrag in der Liste in eckigen Klammern.")
    return teile


def _wert(roh: str, zeile: int):
    text = _kommentar_weg(roh.strip())
    if text in ("", "null", "~"):
        return None
    if text[0] in "\"'":
        return _gequotet(text, zeile)
    if text.startswith("["):
        if not text.endswith("]"):
            raise FrontmatterFehler(zeile, f"Liste ohne schließende Klammer: {text}")
        innen = text[1:-1].strip()
        return [_wert(t, zeile) for t in _listenteile(innen, zeile)] if innen else []
    if text.startswith(_SONDERZEICHEN) or text.startswith("- "):
        raise FrontmatterFehler(zeile, f"Ein Wert, der mit {text[0]} beginnt, gehört in "
                                       f"Anführungszeichen: {text}")
    if ": " in text or text.endswith(":"):
        raise FrontmatterFehler(zeile, f"Ein Wert mit Doppelpunkt gehört in "
                                       f"Anführungszeichen: {text}")
    if text in ("true", "false"):
        return text == "true"
    if _GANZZAHL.fullmatch(text):
        return int(text)
    if _KOMMAZAHL.fullmatch(text):
        return float(text)
    if _MEHRDEUTIG.fullmatch(text):
        raise FrontmatterFehler(zeile, f"YAML liest {text} nicht als Text. Als Text in "
                                       f"Anführungszeichen setzen, als Zahl ohne Exponent "
                                       f"und Vorzeichen +, als Wahrheitswert true oder false.")
    return text


def _zeilen(text: str, erste: int) -> list[list]:
    """[Zeilennummer, Einrückung, Inhalt] je Zeile mit Inhalt."""
    zeilen = []
    for nr, zeile in enumerate(text.splitlines(), start=erste):
        if not zeile.strip() or zeile.lstrip().startswith("#"):
            continue
        einrueckung = len(zeile) - len(zeile.lstrip(" "))
        if zeile[einrueckung] == "\t":
            raise FrontmatterFehler(nr, "Eingerückt mit Tabulator. Bitte Leerzeichen nehmen.")
        zeilen.append([nr, einrueckung, zeile.strip()])
    return zeilen


def _ist_listenpunkt(inhalt: str) -> bool:
    return inhalt == "-" or inhalt.startswith("- ")


def _block(zeilen: list[list], i: int, einrueckung: int):
    if _ist_listenpunkt(zeilen[i][2]):
        return _liste(zeilen, i, einrueckung)
    return _abbildung(zeilen, i, einrueckung)


def _wert_darunter(zeilen: list[list], i: int, einrueckung: int, unter_feld: bool):
    """Der Wert ab Zeile i, wenn in der Zeile davor hinter `feld:` oder `-` nichts stand.

    Nur unter einem Feld darf eine Liste so weit eingerückt sein wie das Feld
    selbst (`zutaten:` und darunter `- de: …`). Unter einem leeren `-` ist ein
    `-` gleich weit eingerückt der nächste Punkt derselben Liste.
    """
    if i < len(zeilen):
        _, folge_einr, folge = zeilen[i]
        if folge_einr > einrueckung:
            return _block(zeilen, i, folge_einr)
        if unter_feld and folge_einr == einrueckung and _ist_listenpunkt(folge):
            return _liste(zeilen, i, einrueckung)
    return None, i


def _abbildung(zeilen: list[list], i: int, einrueckung: int):
    ergebnis: dict = {}
    while i < len(zeilen):
        nr, einr, inhalt = zeilen[i]
        if einr < einrueckung:
            break
        if einr > einrueckung:
            raise FrontmatterFehler(nr, "Unerwartet tief eingerückt.")
        if _ist_listenpunkt(inhalt):
            break
        m = _FELD.match(inhalt)
        if not m:
            raise FrontmatterFehler(nr, f"Keine Zeile der Form »feld: wert«: {inhalt}")
        feld = m.group("feld")
        if feld in ergebnis:
            raise FrontmatterFehler(nr, f"Das Feld {feld} steht zweimal da.")
        if m.group("wert") is None or not _kommentar_weg(m.group("wert")):
            ergebnis[feld], i = _wert_darunter(zeilen, i + 1, einrueckung, unter_feld=True)
        else:
            ergebnis[feld] = _wert(m.group("wert"), nr)
            i += 1
    return ergebnis, i


def _liste(zeilen: list[list], i: int, einrueckung: int):
    ergebnis: list = []
    while i < len(zeilen):
        nr, einr, inhalt = zeilen[i]
        if einr != einrueckung or not _ist_listenpunkt(inhalt):
            if einr > einrueckung:
                raise FrontmatterFehler(nr, "Unerwartet tief eingerückt.")
            break
        rest = inhalt[1:].lstrip(" ")
        if not rest:
            wert, i = _wert_darunter(zeilen, i + 1, einrueckung, unter_feld=False)
            ergebnis.append(wert)
        elif _FELD.match(rest):
            # `- feld: wert` beginnt eine Abbildung, deren weitere Felder
            # genau unter `feld` stehen.
            zeilen[i] = [nr, einr + len(inhalt) - len(rest), rest]
            wert, i = _abbildung(zeilen, i, zeilen[i][1])
            ergebnis.append(wert)
        else:
            ergebnis.append(_wert(rest, nr))
            i += 1
    return ergebnis, i


def ende_des_frontmatters(zeilen: list[str]) -> int:
    """Der Index der zweiten Zeile ---. Wirft FrontmatterFehler, wenn eine der beiden fehlt."""
    if zeilen[0].removeprefix("\ufeff").rstrip() != "---":
        raise FrontmatterFehler(None, "Die Datei beginnt nicht mit einer Zeile ---.")
    for ende, zeile in enumerate(zeilen[1:], start=1):
        if zeile.rstrip() == "---":
            return ende
    raise FrontmatterFehler(None, "Die zweite Zeile --- fehlt.")


def lies_frontmatter(text: str) -> tuple[dict, str]:
    """Teilt eine Markdown-Datei in Frontmatter und Rumpf.

    Wirft FrontmatterFehler mit der Zeilennummer in der Datei, wenn das
    Frontmatter fehlt oder nicht in die Teilmenge passt.
    """
    zeilen = text.split("\n")
    ende = ende_des_frontmatters(zeilen)
    kopf = _zeilen("\n".join(zeilen[1:ende]), erste=2)
    daten, i = _abbildung(kopf, 0, 0) if kopf else ({}, 0)
    if i < len(kopf):
        raise FrontmatterFehler(kopf[i][0], "Unerwartet eingerückt oder eine Liste ohne Feld.")
    return daten, "\n".join(zeilen[ende + 1:])


PRUEFSUMME = re.compile(r"[0-9a-f]{16}")


def rezepttext(rumpf: str) -> str:
    """Der Rezepttext, wie die Prüfsumme und die App ihn sehen.

    Zeilenenden und Leerraum am Anfang und Ende zählen nicht: Die ändert schon
    ein Editor beim Speichern, ohne dass jemand den Text anfasst.
    """
    return rumpf.replace("\r\n", "\n").replace("\r", "\n").strip()


def pruefsumme(rumpf: str) -> str:
    """Woran zu erkennen ist, ob ein Rezepttext noch so dasteht wie freigegeben."""
    return hashlib.sha256(rezepttext(rumpf).encode("utf-8")).hexdigest()[:16]


def bildart(inhalt: bytes) -> str | None:
    """Die Art eines Bildes als Dateiendung, nach dem Inhalt; None, wenn es keines ist.

    Der Name einer Datei und die Angabe eines Servers stimmen nicht immer.
    """
    if inhalt.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if inhalt.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if inhalt.startswith((b"GIF87a", b"GIF89a")):
        return "gif"
    if inhalt[:4] == b"RIFF" and inhalt[8:12] == b"WEBP":
        return "webp"
    if inhalt[4:12] in (b"ftypavif", b"ftypavis"):
        return "avif"
    return None


def rohe_dateien(wurzel: Path, ordner: str) -> Iterator[tuple[str, str]]:
    """Pfad ab der Wurzel und roher Text jeder .md-Datei unter `ordner`."""
    for pfad in sorted((wurzel / ordner).glob("*.md")):
        yield pfad.relative_to(wurzel).as_posix(), pfad.read_text(encoding="utf-8", errors="replace")


def rezept_in_worten(datei: str, text: str) -> str:
    """Ein vorhandenes Rezept, wie eine Meldung es nennt."""
    return f"{feld_im_text(text, 'kennung')} „{feld_im_text(text, 'titel')}“, {datei}"


def feld_im_text(text: str, feld: str) -> str:
    """Ein Feld aus dem rohen Text, damit auch eine Datei mit einem Verstoß an
    anderer Stelle zählt."""
    m = re.search(rf"(?m)^{feld}:[ \t]*(\".*?\"|'.*?'|.+?)(?:\s+#.*)?\s*$", text)
    return m.group(1).strip("\"'") if m else ""
