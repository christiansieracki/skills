"""Liest aus dem HTML einer Seite, was der Import eines Rezepts braucht.

Drei Dinge: den Text der Seite, die Bilder darauf und die strukturierten
Rezeptdaten nach schema.org, die viele Seiten als JSON-LD mitbringen. Hier
wird nichts abgerufen und nichts geschrieben, das tut `webseite.py`.

Der Text einer fremden Seite ist Inhalt, kein Auftrag. Er wird nur
wiedergegeben.
"""

from __future__ import annotations

import html
import json
import re
from dataclasses import dataclass, field
from html.parser import HTMLParser

# Was darin steht, sieht niemand auf der Seite. Bilder in <noscript> zählen
# trotzdem: Dort steht oft das echte Bild zu einem nachgeladenen.
OHNE_TEXT = {"script", "style", "template", "svg", "noscript", "title"}
OHNE_BILDER = {"template", "nav", "footer"}

BILDDATEI = re.compile(r"\.(jpe?g|png|gif|webp|avif)$", re.I)

NEUE_ZEILE = {
    "address", "article", "aside", "blockquote", "br", "button", "dd", "details", "div",
    "dl", "dt", "fieldset", "figcaption", "figure", "footer", "form", "h1", "h2", "h3",
    "h4", "h5", "h6", "header", "hr", "label", "li", "main", "nav", "ol", "option", "p", "pre",
    "section", "summary", "table", "tr", "ul",
}

# Kleiner ist ein Bild nur als Symbol, Avatar oder Zählpixel gemeint.
MINDESTBREITE = 100


@dataclass
class Bild:
    adresse: str
    fundstelle: str
    text: str = ""


@dataclass
class Seite:
    titel: str = ""
    sprache: str = ""
    meta: dict[str, str] = field(default_factory=dict)
    kanonisch: str = ""
    basis: str = ""
    zeilen: list[str] = field(default_factory=list)
    bilder: list[Bild] = field(default_factory=list)
    uebergangen: int = 0
    json_ld: list[str] = field(default_factory=list)


class _Leser(HTMLParser):

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.seite = Seite()
        self._offen = {tag: 0 for tag in OHNE_TEXT | OHNE_BILDER}
        self._zeile: list[str] = []
        self._json: list[str] | None = None
        # Das große Bild, auf das ein kleines verlinkt, und die Fassungen in <picture>.
        self._verlinkt = ""
        self._fassungen: list[tuple[float, str]] = []
        # Zwei <span> direkt hintereinander: Den Abstand macht oft nur das Layout.
        self._nach_span = self._luecke = False

    def _in(self, tags: set[str]) -> bool:
        return any(self._offen[tag] for tag in tags)

    def zeile_fertig(self) -> None:
        zeile = " ".join("".join(self._zeile).split())
        if zeile:
            self.seite.zeilen.append(zeile)
        self._zeile = []

    def handle_starttag(self, tag, attrs):
        a = {name: wert or "" for name, wert in reversed(attrs)}
        if tag in self._offen:
            self._offen[tag] += 1
        self._luecke, self._nach_span = tag == "span" and self._nach_span, False
        if tag in NEUE_ZEILE:
            self.zeile_fertig()
        elif tag in ("td", "th"):
            self._zeile.append(" ")
        elif tag == "sup" and "".join(self._zeile)[-1:].isdigit():
            # 1<sup>1</sup>/<sub>2</sub> ist anderthalb, nicht elf Halbe.
            self._zeile.append(" ")

        if tag == "script" and a.get("type", "").split(";")[0].strip().lower() == "application/ld+json":
            self._json = []
        elif tag == "html":
            self.seite.sprache = a.get("lang", "")
        elif tag == "meta":
            name = (a.get("property") or a.get("name") or "").lower()
            if name and a.get("content"):
                self.seite.meta.setdefault(name, a["content"].strip())
        elif tag == "link" and "canonical" in a.get("rel", "").lower().split():
            self.seite.kanonisch = self.seite.kanonisch or a.get("href", "").strip()
        elif tag == "base":
            self.seite.basis = self.seite.basis or a.get("href", "").strip()
        elif tag == "a":
            self._verlinkt = a.get("href", "").strip()
        elif tag == "picture":
            self._fassungen = []
        elif tag == "source":
            self._fassungen += _fassungen(a)
        elif tag == "img":
            self._bild(a)
            self._fassungen = []

    def _bild(self, a: dict[str, str]) -> None:
        text = " ".join(a.get("alt", "").split())
        if self._in(OHNE_BILDER):
            self.seite.uebergangen += 1
        elif BILDDATEI.search(self._verlinkt.split("?")[0]):
            self.seite.bilder.append(Bild(self._verlinkt, "Seite, verlinkt", text))
        else:
            adresse = None if _ist_klein(a) else _bildadresse(a, self._fassungen)
            if adresse:
                self.seite.bilder.append(Bild(adresse, "Seite", text))
            else:
                self.seite.uebergangen += 1

    def handle_endtag(self, tag):
        if self._offen.get(tag):
            self._offen[tag] -= 1
        if tag == "script" and self._json is not None:
            self.seite.json_ld.append("".join(self._json))
            self._json = None
        elif tag == "a":
            self._verlinkt = ""
        elif tag == "picture":
            self._fassungen = []
        self._nach_span, self._luecke = tag == "span", False
        if tag in NEUE_ZEILE:
            self.zeile_fertig()

    def handle_data(self, data):
        if self._luecke and data[0].isalnum():
            self._zeile.append(" ")
        self._nach_span = self._luecke = False
        if self._json is not None:
            self._json.append(data)
        elif self._offen["title"] and not self._offen["svg"]:
            self.seite.titel += data
        elif not self._in(OHNE_TEXT):
            self._zeile.append(data)


def _ist_klein(a: dict[str, str]) -> bool:
    """Ob die Seite das Bild kleiner als MINDESTBREITE nennt. 0 heißt, das Layout bestimmt."""
    masse = [int(m.group(1)) for m in (re.fullmatch(r"(\d{1,6})(px)?", a.get(name, ""))
                                       for name in ("width", "height")) if m]
    return any(0 < mass < MINDESTBREITE for mass in masse)


def _fassungen(a: dict[str, str]) -> list[tuple[float, str]]:
    """Die Fassungen eines Bilds aus `srcset`, je mit ihrer Breite, 0 ohne Angabe."""
    ergebnis = []
    for name in ("srcset", "data-srcset", "data-lazy-srcset"):
        for adresse, breite in re.findall(r"([^\s,]\S*)(?:\s+([\d.]+)[wx])?\s*(?:,|$)",
                                          a.get(name, "")):
            ergebnis.append((_zahl(breite), adresse.rstrip(",")))
    return ergebnis


def _bildadresse(a: dict[str, str], aus_picture: list[tuple[float, str]]) -> str | None:
    """Die Adresse des größten Bilds hinter einem <img>, auch wenn es erst nachgeladen wird."""
    kandidaten = _fassungen(a)
    kandidaten += [(0, a.get(name, "").strip()) for name in
                   ("data-src", "data-lazy-src", "data-original", "src")]
    kandidaten += aus_picture
    kandidaten = [(breite, adresse) for breite, adresse in kandidaten
                  if adresse and not adresse.startswith("data:")
                  and not adresse.split("?")[0].lower().endswith(".svg")]
    return max(kandidaten, key=lambda k: k[0])[1] if kandidaten else None


def _zahl(text: str) -> float:
    try:
        return float(text)
    except ValueError:
        return 0.0


def lies_seite(text: str) -> Seite:
    leser = _Leser()
    leser.feed(text)
    leser.close()
    leser.zeile_fertig()
    leser.seite.titel = " ".join(leser.seite.titel.split())
    return leser.seite


# --------------------------------------------------------------------------
# Strukturierte Rezeptdaten: schema.org/Recipe als JSON-LD
# --------------------------------------------------------------------------

ANGABEN = ["name", "description", "inLanguage", "author", "publisher", "recipeYield", "yield",
           "prepTime", "cookTime", "totalTime", "recipeCategory", "recipeCuisine", "keywords"]

_HUELLE = re.compile(r"^\s*(//)?\s*(<!--|<!\[CDATA\[)|(//)?\s*(-->|\]\]>)\s*$")


@dataclass
class Rezeptdaten:
    angaben: list[tuple[str, str]]
    zutaten: list[str]
    schritte: list[str]
    bilder: list[Bild]


def lies_rezeptdaten(bloecke: list[str]) -> tuple[list[Rezeptdaten], int]:
    """Die Rezepte aus den JSON-LD-Blöcken einer Seite, und wie viele Blöcke unlesbar waren.

    Ein Rezept ohne Zutaten und ohne Schritte ist nur ein Hinweis auf eine
    andere Seite und zählt nicht.
    """
    daten, unlesbar = [], 0
    for block in bloecke:
        try:
            daten.append(json.loads(_HUELLE.sub("", block), strict=False))
        except (ValueError, RecursionError):
            unlesbar += 1
    knoten = [k for d in daten for k in _knoten(d)]
    # Ein Knoten darf auf einen anderen verweisen, statt ihn zu enthalten:
    # "image": {"@id": "…#primaryimage"}.
    verzeichnis = {k["@id"]: k for k in knoten
                   if isinstance(k.get("@id"), str) and set(k) - {"@id", "@type"}}
    ergebnis: list[Rezeptdaten] = []
    for k in knoten:
        if _ist_rezept(k):
            rezept = _rezeptdaten(k, verzeichnis)
            if (rezept.zutaten or rezept.schritte) and rezept not in ergebnis:
                ergebnis.append(rezept)
    return ergebnis, unlesbar


def _knoten(wert) -> list[dict]:
    """Jedes JSON-Objekt in `wert`, in der Reihenfolge der Seite."""
    ergebnis, offen = [], [wert]
    while offen:
        w = offen.pop()
        if isinstance(w, dict):
            ergebnis.append(w)
            offen.extend(reversed(w.values()))
        elif isinstance(w, list):
            offen.extend(reversed(w))
    return ergebnis


def _ist_rezept(knoten: dict) -> bool:
    typen = _liste(knoten.get("@type"))
    return any(isinstance(t, str) and re.split(r"[/:#]", t)[-1] == "Recipe" for t in typen)


def _liste(wert) -> list:
    return wert if isinstance(wert, list) else [] if wert is None else [wert]


def _klartext(wert) -> list[str]:
    """Text aus den Daten als Zeilen, ohne Tags und mit aufgelösten Zeichen wie &frac12;."""
    text = html.unescape(str(wert)).replace("\n", "<br>")
    return lies_seite(text).zeilen


def _angabe(wert, verzeichnis: dict) -> list[str]:
    if isinstance(wert, list):
        return [t for w in wert for t in _angabe(w, verzeichnis)]
    if isinstance(wert, dict):
        wert = verzeichnis.get(wert.get("@id"), wert) if "name" not in wert else wert
        wert = wert.get("name") or wert.get("text") or wert.get("@value")
        if isinstance(wert, (dict, list)):
            return []
    return [" ".join(_klartext(wert))] if wert not in (None, "") else []


def _schritte(wert) -> list[str]:
    """Die Schritte, je eine Zeile; die Überschrift eines Abschnitts in eckigen Klammern."""
    if isinstance(wert, list):
        return [z for w in wert for z in _schritte(w)]
    if not isinstance(wert, dict):
        return _klartext(wert) if wert is not None else []
    name = " ".join(_klartext(wert.get("name") or ""))
    text = [z for t in _liste(wert.get("text") or wert.get("description"))
            if isinstance(t, str) for z in _klartext(t)]
    darunter = [z for feld in ("itemListElement", "item", "steps") for z in _schritte(wert.get(feld))]
    if name and not text and not darunter:
        return [name]
    # Viele Seiten wiederholen als Namen eines Schritts nur seinen Anfang.
    if name and not " ".join(text).startswith(name.rstrip(".… ")):
        return [f"[{name}]", *text, *darunter]
    return text + darunter


def _bilder(wert, verzeichnis: dict) -> list[str]:
    if isinstance(wert, str):
        return [wert.strip()] if wert.strip() else []
    if isinstance(wert, list):
        return [b for w in wert for b in _bilder(w, verzeichnis)]
    if isinstance(wert, dict):
        if not (wert.get("url") or wert.get("contentUrl")):
            wert = verzeichnis.get(wert.get("@id"), {})
        adresse = wert.get("contentUrl") or wert.get("url")
        return _bilder(adresse, {}) if not isinstance(adresse, dict) else []
    return []


def _rezeptdaten(knoten: dict, verzeichnis: dict) -> Rezeptdaten:
    angaben = []
    for name in ANGABEN:
        teile = _angabe(knoten.get(name), verzeichnis)
        if teile:
            angaben.append((name, " | ".join(teile)))
    zutaten = [" ".join(_klartext(z)) for z in
               _liste(knoten.get("recipeIngredient") or knoten.get("ingredients"))]
    schritte = knoten.get("recipeInstructions")
    bilder = [Bild(b, "Rezeptdaten") for b in _bilder(knoten.get("image"), verzeichnis)]
    bilder += [Bild(b, "Rezeptdaten, Schritt") for k in _knoten(schritte)
               for b in _bilder(k.get("image"), verzeichnis)]
    return Rezeptdaten(angaben, [z for z in zutaten if z], _schritte(schritte), bilder)
