# Datenmodell

Maßgeblich für das Plugin und die App. Was hier steht, schreibt das Plugin,
prüft `scripts/pruefen.py` und liest die App. Weicht eines davon ab, gilt
dieses Dokument, und das Abweichende wird nachgezogen. Die Begriffe stehen im
Glossar, `glossary.md` daneben.

## Zwei Arten von Datenorten

Es gibt eine **Rezeptsammlung** für alle Haushalte und je **Haushalt** einen
eigenen Ort auf seinem OneDrive (ADR 0003 unter `docs/adr/kochen/`). Beide
erkennt man an ihrer Markerdatei. Die Skripte suchen sie ab dem Ordner, in dem
sie aufgerufen werden, aufwärts, oder nehmen den Ordner aus `--wurzel`. Wie der
Ordner heißt und wo OneDrive ihn ablegt, ist damit gleich.

### Rezeptsammlung

```
Rezeptsammlung/
  rezeptsammlung.json      Markerdatei mit den Erfassern
  README.md
  rezepte/                 ein Rezept je Datei
  quellen/                 eine Quelle je Datei
  bilder/                  Bilder der Rezepte, Cover der Quellen
  sicherungen/             Sicherungskopien der Webseiten
  index/                   der Index je Erfasser, erzeugt
  vormerkungen/            Vormerkungen der Haushalte
```

### Haushalt

```
Haushalt/
  haushalt.json            Markerdatei mit Personen, Mahlzeiten, Grundvorrat
  README.md
  speiseplan/              eine Datei je Tag
  kochprotokoll/           eine Datei je Eintrag
```

Beides legt `scripts/anlegen.py` an. Es überschreibt nie eine vorhandene Datei
und kann deshalb gefahrlos ein zweites Mal laufen.

## Markerdateien und Formatversion

Beide Markerdateien sind JSON in UTF-8, damit die App sie ohne Umweg liest.
Beide tragen `formatversion`, eine ganze Zahl. Dieses Plugin kennt
Formatversion **1**.

**Ist die Formatversion neuer, als Plugin oder App kennen, schreiben sie
nichts in diesen Ordner** und sagen im Klartext, dass sie aktualisiert werden
müssen. `pruefen.py` prüft dann auch nicht, denn es kennt die neuen Regeln
nicht. Eine höhere Formatversion gibt es nur, wenn sich das Datenmodell so
ändert, dass ein älteres Plugin falsch schreiben würde.

Ein Feld, das hier nicht steht, ist ein Verstoß. So fällt ein Tippfehler wie
`portion` statt `portionen` auf, statt stillschweigend ignoriert zu werden.

### `rezeptsammlung.json`

```json
{
  "formatversion": 1,
  "name": "Rezeptsammlung",
  "erfasser": [
    { "name": "Erna", "nummer": "01" },
    { "name": "Paul", "nummer": "02" }
  ]
}
```

| Feld | Pflicht | Inhalt |
|---|---|---|
| `formatversion` | ja | ganze Zahl ab 1 |
| `name` | ja | Name der Sammlung |
| `erfasser` | ja | Liste der Erfasser, anfangs leer |
| `erfasser[].name` | ja | Name, einmalig in der Liste |
| `erfasser[].nummer` | ja | **Erfassernummer**, zwei Ziffern als Text, etwa `"01"`, einmalig |

### `haushalt.json`

```json
{
  "formatversion": 1,
  "name": "Haushalt Beispiel",
  "personen": [
    { "name": "Anna", "konto": "anna@example.com" },
    { "name": "Ben", "konto": null }
  ],
  "mahlzeiten": [
    { "kennung": "fruehstueck", "name": "Frühstück", "personen": 2 },
    { "kennung": "mittag", "name": "Mittagessen", "personen": 2 },
    { "kennung": "abend", "name": "Abendessen", "personen": 2 }
  ],
  "grundvorrat": ["Salz", "Pfeffer", "Öl"]
}
```

| Feld | Pflicht | Inhalt |
|---|---|---|
| `formatversion` | ja | ganze Zahl ab 1 |
| `name` | ja | Name des Haushalts |
| `personen` | ja | mindestens eine Person |
| `personen[].name` | ja | Name, einmalig im Haushalt |
| `personen[].konto` | nein | Microsoft-Konto, mit dem die Person sich in der App anmeldet; `null` oder weggelassen für eine Person ohne Konto, etwa ein Kind. Sie zählt bei der Personenzahl trotzdem mit. Ein Konto steht höchstens einmal da. |
| `mahlzeiten` | ja | mindestens eine Mahlzeit, die es in diesem Haushalt gibt, in der Reihenfolge des Tages. Jede lässt sich an jedem Tag planen; welche an einem Tag gefüllt ist, entscheidet der Speiseplan. |
| `mahlzeiten[].kennung` | ja | klein, ohne Leerzeichen, etwa `abend`; einmalig. Der Speiseplan verweist darauf. |
| `mahlzeiten[].name` | ja | wie die App sie zeigt |
| `mahlzeiten[].personen` | ja | Standard-Personenzahl, ganze Zahl ab 1 |
| `grundvorrat` | ja | Zutaten, die immer im Haus sind, mit ihrem deutschen Namen wie in der normalisierten Zutatenliste; jede höchstens einmal. Darf leer sein. |

`anlegen.py haushalt` braucht mindestens eine Person und lehnt einen Namen oder
ein Konto ab, das zweimal kommt. Es legt die Mahlzeiten `fruehstueck`, `mittag`
und `abend` an, jede mit so vielen Personen, wie es nennt, und den Grundvorrat
Salz, Pfeffer, Öl. Alles Weitere trägt man in der Datei nach.

Rezeptsammlung und Haushalt liegen in getrennten Ordnern. `anlegen.py` legt
keine Markerdatei neben die der anderen Art, und `pruefen.py` prüft einen
Ordner mit beiden nicht.

## Kennung

Jedes Rezept und jede Quelle hat eine **Kennung**: ein Präfix, die
Erfassernummer und eine laufende Nummer des Erfassers, vierstellig. Das Muster
stammt aus ADR-0011 des Volleyball-Plugins: Jeder Erfasser vergibt nur in
seinem eigenen Bereich, deshalb vergeben zwei Erfasser, die gleichzeitig
importieren, nie dieselbe Kennung.

| Was | Präfix | Beispiel |
|---|---|---|
| Rezept | `re-` | `re-010001`, das erste Rezept von Erfasser 01 |
| Quelle | `qu-` | `qu-020003`, die dritte Quelle von Erfasser 02 |

Eine vergebene Kennung ändert sich nie. Der Dateiname beginnt mit ihr, danach
folgt ein lesbarer Teil aus dem Titel: `rezepte/re-010001-kichererbsencurry.md`.
Ohne lesbaren Teil, `re-010001.md`, geht es auch.
Das Feld `erfasser` einer Datei ist dieselbe Nummer, die in ihrer Kennung
steht, und steht unter `erfasser` in `rezeptsammlung.json`.

## Frontmatter

Rezepte und Quellen sind Markdown mit Frontmatter in YAML zwischen zwei Zeilen
`---`. Gelesen wird eine kleine Teilmenge von YAML, die für alles hier reicht:

- `feld: wert` mit Text, ganzer Zahl, Kommazahl mit Punkt, `true`, `false`
  oder `null`
- `feld:` und darunter, eingerückt mit Leerzeichen, weitere Felder
- Listen mit `- ` je Zeile, auch Listen von Feldgruppen (`- de: …` und darunter
  `en: …` genau unter `de`)
- Listen in eckigen Klammern: `[curry, vegetarisch]`
- Kommentare ab ` #`

Text in Anführungszeichen, wenn er mit einem Sonderzeichen wie `[`, `{`, `&`,
`*`, `!`, `|`, `>` beginnt, `: ` enthält oder eine Zahl ist, die Text bleiben
soll: Erfassernummer `"01"`, ISBN `"9783161484100"`, ein Titel `"1984"`.
Ebenso alles, was YAML ohne Anführungszeichen nicht als Text liest: `yes`,
`no`, `on`, `off`, `True`, `NULL`, `1e3`, `+5`, `0x1F`. Im Text in
Anführungszeichen maskiert `\"` ein Anführungszeichen und `\\` einen
Backslash. Mehrzeilige Werte mit `|` oder `>`, Tabulatoren und `{…}` gibt es
nicht. `pruefen.py` meldet all das mit der Zeilennummer, statt es anders zu
lesen, als YAML es meint.

Ein Datum wie `erfasst: 2026-12-20` steht ohne Anführungszeichen. Das Plugin
liest es als Text, eine YAML-Bibliothek wie die der App als Datum; beide
meinen denselben Tag.

## Das Rezept

Eine Datei je Rezept unter `rezepte/`. Unter dem Frontmatter steht der
**Rezepttext**: die wortgetreue Abschrift aus der Quelle, in ihrer Sprache, mit
ihren Mengen und Einheiten, auch Cups und Unzen. Er wird nach dem Import nie
verändert, auch nicht für einen Tippfehler (ADR 0001). Alles, was dazukommt,
steht im Frontmatter: die Angaben zur Quelle und die **Erschließung**, die
korrigiert werden darf.

```markdown
---
kennung: re-010001
titel: Kichererbsencurry
sprache: de
quelle: qu-010001
seite: 112
portionen: 4
bilder: [bilder/re-010001-1.jpg]
erfasser: "01"
erfasst: 2026-12-20
kueche:
  - de: Indisch
    en: Indian
gerichtart: [hauptgericht]
hauptzutaten:
  - de: Kichererbsen
    en: chickpeas
aufwand: mittel
zeit_aktiv: 20
zeit_gesamt: 45
schlagworte:
  de: [Curry, vegetarisch]
  en: [curry, vegetarian]
zutaten:
  - de: Kichererbsen, gekocht
    en: chickpeas, cooked
    menge: 480
    einheit: g
  - de: Salz
    en: salt
grundrezepte: [re-010007]
---

# Kichererbsencurry

Die Zwiebel fein hacken …
```

### Angaben zur Quelle

| Feld | Pflicht | Inhalt |
|---|---|---|
| `kennung` | ja | `re-` und sechs Ziffern, siehe Kennung |
| `titel` | ja | wie in der Quelle |
| `sprache` | ja | Sprache des Rezepttexts als Kürzel: `de`, `en`, … |
| `quelle` | ja | Kennung einer Quelle unter `quellen/`, oder `eigen` für ein Rezept aus dem Kopf eines Erfassers |
| `seite` | bei Buch und Dokument | Seite, wie sie in der Quelle steht: `112`, über zwei Seiten `"112-113"`, auch `"xii"` |
| `adresse` | bei Webseite | die Adresse genau dieses Rezepts, mit `http://` oder `https://` |
| `sicherung` | bei Webseite | Pfad unter `sicherungen/` zur Sicherungskopie der Seite, etwa `sicherungen/re-010002.html` |
| `portionen` | ja | für wie viele Portionen das Rezept gerechnet ist, ganze Zahl ab 1 |
| `bilder` | nein | Pfade unter `bilder/`, alle Bilder der Quelle zu diesem Rezept |
| `erfasser` | ja | Erfassernummer als Text, `"01"` |
| `erfasst` | ja | Datum des Imports, `2026-12-20` |

Welche der Felder `seite`, `adresse` und `sicherung` dastehen, folgt aus der
Art der Quelle; die anderen stehen nicht da. Bei `quelle: eigen` steht keines.
Alle Pfade sind relativ zur Wurzel der Rezeptsammlung, liegen in ihrem Ordner,
ohne `..`, und die Datei muss da sein.

### Erschließung

Zweisprachig, damit die Suche auf Deutsch und Englisch Rezepte beider
Sprachen findet. Der Rezepttext bleibt dabei, wie er ist.

| Feld | Pflicht | Inhalt |
|---|---|---|
| `kueche` | ja | Liste, je Eintrag `de` und `en`: `Indisch` / `Indian` |
| `gerichtart` | ja | Liste aus den Gerichtarten unten |
| `hauptzutaten` | ja | Liste, je Eintrag `de` und `en`: was das Gericht ausmacht |
| `aufwand` | ja | `leicht`, `mittel` oder `aufwendig` |
| `zeit_aktiv` | nein | Minuten, in denen man selbst am Herd steht; höchstens `zeit_gesamt` |
| `zeit_gesamt` | ja | Minuten vom Anfang bis zum Essen, mit Garen, Ruhen und Marinieren |
| `schlagworte` | ja | darunter `de` und `en`, je eine Liste mit mindestens einem Schlagwort |
| `zutaten` | ja | die normalisierte Zutatenliste, siehe unten |
| `grundrezepte` | nein | Kennungen von Rezepten, auf die der Rezepttext verweist, etwa „Garam Masala, siehe Seite 12“ |

**Gerichtart:**

| Wert | Deutsch | Englisch |
|---|---|---|
| `hauptgericht` | Hauptgericht | main course |
| `beilage` | Beilage | side dish |
| `vorspeise` | Vorspeise | starter |
| `suppe` | Suppe | soup |
| `salat` | Salat | salad |
| `dessert` | Dessert | dessert |
| `gebaeck` | Gebäck | baking |
| `fruehstueck` | Frühstück | breakfast |
| `snack` | Snack | snack |
| `getraenk` | Getränk | drink |
| `grundrezept` | Grundrezept | basic recipe |

`grundrezept` ist, worauf andere Rezepte verweisen: Gewürzmischung, Fond,
Teig, Sauce.

**Aufwand:** `leicht` (easy), `mittel` (medium), `aufwendig` (involved).

### Die normalisierte Zutatenliste

Aus ihr rechnet die App Portionen um und die Einkaufsliste zusammen, über
Rezepte beider Sprachen hinweg. Der Rezepttext bleibt daneben, wie er ist.

| Feld | Pflicht | Inhalt |
|---|---|---|
| `de` | ja | deutscher Name der Zutat, so allgemein, dass gleiche Zutaten verschiedener Rezepte gleich heißen |
| `en` | ja | englischer Name |
| `menge` | mit `einheit` | Zahl über 0 für die `portionen` des Rezepts, Kommazahl mit Punkt |
| `einheit` | mit `menge` | `g`, `ml` oder `stueck` |

`menge` und `einheit` stehen beide da oder beide nicht. Ohne beide heißt es
„nach Bedarf“, etwa Salz zum Abschmecken. Cups, Unzen, Esslöffel und Bund
rechnet Claude beim Import in Gramm oder Milliliter um; `stueck` bleibt für
Zählbares wie Eier und Zwiebeln.

## Die Quelle

Eine Datei je Buch, Webseite oder Dokument unter `quellen/`. Unter dem
Frontmatter darf eine Notiz stehen.

```markdown
---
kennung: qu-010001
art: buch
titel: Erfundenes Currybuch
autor: Erna Beispiel
verlag: Testverlag
isbn: "9783161484100"
sprache: de
cover: bilder/qu-010001-cover.jpg
standort: Regal in der Küche
erfasser: "01"
erfasst: 2026-12-20
---
```

| Feld | Buch | Webseite | Dokument | Inhalt |
|---|---|---|---|---|
| `kennung` | ja | ja | ja | `qu-` und sechs Ziffern |
| `art` | ja | ja | ja | `buch`, `webseite` oder `dokument` |
| `titel` | ja | ja | ja | |
| `autor` | ja | kann | kann | |
| `verlag` | kann | – | kann | |
| `isbn` | kann | – | – | als Text, mit gültiger Prüfziffer; ISBN-10 oder ISBN-13, Striche erlaubt |
| `sprache` | kann | kann | kann | Kürzel wie beim Rezept |
| `cover` | kann | kann | kann | Pfad unter `bilder/` |
| `standort` | kann | – | kann | wo man sie findet: „Regal in der Küche“, „Kindle“, „PDF auf OneDrive“ |
| `adresse` | – | ja | kann | bei einer Webseite ihre Startseite, etwa `https://www.chefkoch.de` |
| `erfasser` | ja | ja | ja | wie beim Rezept |
| `erfasst` | ja | ja | ja | wie beim Rezept |

Eine Webseite ist eine Quelle für alle Rezepte von ihr. Die Adresse des
einzelnen Rezepts und seine Sicherungskopie stehen im Rezept.

## Skripte

Python mit Standardbibliothek, aufgerufen mit dem Python des Rechners. Jedes
nimmt `--wurzel PFAD`; ohne sucht es die Markerdatei ab dem aktuellen Ordner
aufwärts.

| Skript | Was es tut |
|---|---|
| `anlegen.py rezeptsammlung` | legt Markerdatei, README und Ordner einer Rezeptsammlung an, soweit sie fehlen |
| `anlegen.py haushalt --name … --person Anna=anna@example.com --person Ben` | dasselbe für einen Haushalt; `--person` mindestens einmal, mit `=Konto` oder ohne |
| `pruefen.py` | prüft Markerdatei, Rezepte und Quellen gegen dieses Datenmodell und nennt jeden Verstoß mit Datei und Feld; Rückgabe 1 bei Verstößen, 2 wenn es nicht prüfen konnte |
| `pruefen.py rezepte/re-010001-….md` | meldet nur die Verstöße dieser Dateien |
