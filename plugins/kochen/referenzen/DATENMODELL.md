# Datenmodell

Maßgeblich für die Rezeptsammlung. Was hier steht, schreibt das Plugin, prüft
`scripts/pruefen.py` und lädt das Plugin in die App hoch. Weicht eines davon
ab, gilt dieses Dokument, und das Abweichende wird nachgezogen. Die Begriffe
stehen im Glossar, `glossary.md` daneben.

## Wo die Daten liegen

Die **Rezeptsammlung** ist ein Ordner auf dem Rechner des Erfassers und dort
maßgeblich. Die App zeigt eine Kopie, die das Plugin hochlädt: Rezepte mit
Erschließung, Quellen und Bilder. `sicherungen/` lädt es nicht hoch. In welcher
Form, steht unter „Was hochgeladen wird“.

Was ein **Haushalt** erzeugt, liegt nur in der Datenbank der App: Personen,
Mahlzeiten, Grundvorrat, Speiseplan, Einkaufsliste und Kochprotokoll, ebenso
die **Vormerkungen**. Wie das aussieht, beschreibt das App-Repo, nicht dieses
Dokument (ADR 0003 und 0004 unter `docs/adr/kochen/`).

Die Skripte erkennen die Rezeptsammlung an ihrer Markerdatei. Sie suchen sie ab
dem Ordner, in dem sie aufgerufen werden, aufwärts, oder nehmen den Ordner aus
`--wurzel`. Wie er heißt und wo er liegt, ist damit gleich.

```
Rezeptsammlung/
  rezeptsammlung.json      Markerdatei mit den Erfassern
  README.md
  rezepte/                 ein Rezept je Datei
  quellen/                 eine Quelle je Datei
  bilder/                  Bilder der Rezepte, Cover der Quellen
  sicherungen/             Sicherungskopien der Webseiten
```

Sie legt `scripts/anlegen.py` an. Es überschreibt nie eine vorhandene Datei und
kann deshalb gefahrlos ein zweites Mal laufen.

## Markerdatei und Formatversion

Die Markerdatei `rezeptsammlung.json` ist JSON in UTF-8. Sie trägt
`formatversion`, eine ganze Zahl. Dieses Plugin kennt Formatversion **1**.

**Ist die Formatversion neuer, als das Plugin kennt, schreibt es nichts in
diesen Ordner**, lädt nichts hoch und sagt im Klartext, dass es aktualisiert
werden muss. `pruefen.py` prüft dann auch nicht, denn es kennt die neuen Regeln
nicht. Eine höhere Formatversion gibt es nur, wenn sich das Datenmodell so
ändert, dass ein älteres Plugin falsch schreiben würde.

Ein Feld, das hier nicht steht, ist ein Verstoß. So fällt ein Tippfehler wie
`portion` statt `portionen` auf, statt stillschweigend ignoriert zu werden.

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

Die nächste Kennung nennt `scripts/kennung.py`: die höchste laufende Nummer des
Erfassers plus eins. Eine Lücke bleibt frei. Eine Kennung, die noch in einem
Rezept oder einer Quelle steht oder mit der noch ein Bild oder eine
Sicherungskopie beginnt, gilt als vergeben, auch wenn ihre eigene Datei fehlt.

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

Bei einem eigenen Rezept, `quelle: eigen`, ist der Erfasser die Quelle. Der
Rezepttext ist, was er angesagt hat, geordnet und von ihm freigegeben, in
seiner Sprache und mit seinen Einheiten. Danach gilt für ihn dasselbe.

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
pruefsumme: "4f0c1d8e2b7a9365"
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
| `seite` | bei Buch und Dokument | Seite, wie sie in der Quelle steht: `112`, über zwei Seiten `"112-113"`, auch `"xii"`; eine Zahl in anderer Form wie `112f` ist ein Verstoß, weil sie sich nicht vergleichen lässt |
| `adresse` | bei Webseite | die Adresse genau dieses Rezepts, mit `http://` oder `https://`, ohne Sprungmarke und Zählparameter, siehe „Duplikate“ |
| `sicherung` | bei Webseite | Pfad unter `sicherungen/` zur Sicherungskopie der Seite, etwa `sicherungen/re-010002.html` |
| `portionen` | ja | für wie viele Portionen das Rezept gerechnet ist, ganze Zahl ab 1 |
| `bilder` | nein | Pfade unter `bilder/`, alle Bilder der Quelle zu diesem Rezept, dasselbe Foto in mehreren Größen oder Zuschnitten einmal |
| `erfasser` | ja | Erfassernummer als Text, `"01"` |
| `erfasst` | ja | Datum des Imports, `2026-12-20` |
| `pruefsumme` | ja | hält den freigegebenen Rezepttext fest, siehe unten |

Welche der Felder `seite`, `adresse` und `sicherung` dastehen, folgt aus der
Art der Quelle; die anderen stehen nicht da. Bei `quelle: eigen` steht keines.
Alle Pfade sind relativ zur Wurzel der Rezeptsammlung, liegen in ihrem Ordner,
ohne `..`, und die Datei muss da sein. Sie stehen genau so da, wie Ordner und Datei
heißen, auch in Groß- und Kleinschreibung und mit `/`: Windows sähe über einen
Unterschied hinweg, die App nicht.

### Prüfsumme

An der `pruefsumme` erkennt `pruefen.py`, ob der Rezepttext noch der freigegebene
ist. `rezepttext.py festhalten` trägt sie nach dem Import ein und ersetzt nie
eine, die schon dasteht. Sie besteht aus den ersten 16 Zeichen des SHA-256 über
den Rezepttext in UTF-8, mit `\n` als Zeilenende und ohne Leerraum am Anfang und
Ende, und steht in Anführungszeichen.

Passt sie nicht mehr, wurde der Rezepttext geändert und gehört wieder in den
Wortlaut von damals.

### Erschließung

Zweisprachig, damit die Suche auf Deutsch und Englisch Rezepte beider
Sprachen findet. Der Rezepttext bleibt dabei, wie er ist.

Jeder Erfasser darf die Erschließung jedes Rezepts korrigieren, auch eines, das
ein anderer erfasst hat. Eine Korrektur ändert nur die Felder dieser Tabelle;
`erfasser` und `erfasst` nennen weiter den Import.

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
| `grundrezepte` | nein | Kennungen von Rezepten, auf die der Rezepttext verweist, etwa „Garam Masala, siehe Seite 12“; ein Verweis auf ein Rezept, das noch nicht erfasst ist, steht hier nicht |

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
rechnet Claude beim Import um: Festes in `g`, auch Mehl und Zucker, Flüssiges
in `ml`. `stueck` bleibt für Zählbares wie Eier und Zwiebeln.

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

Ein Buch ist eine einzige Quelle für alle Rezepte daraus, gleich wer sie erfasst.
Haben beide eine ISBN, entscheidet sie, und eine ISBN-10 gilt wie die ISBN-13
desselben Buchs. Eine andere Ausgabe mit eigener ISBN ist eine eigene Quelle,
denn sie hat andere Seiten. Fehlt einem von beiden die ISBN, gelten Titel und Autor,
ohne Groß- und Kleinschreibung und Satzzeichen. Beim Autor zählt die Reihenfolge
der Namen nicht, „und“ und „mit“ auch auf Englisch zählen nicht, und es reicht,
wenn alle Namen des einen beim anderen stehen: Von mehreren Autoren dürfen
welche fehlen. Nennt ein Buch keinen Autor, steht unter `autor` der Herausgeber,
sonst der Verlag.

Eine Webseite ist eine einzige Quelle für alle Rezepte von ihr, erkannt am Host ihrer
Adresse ohne `www.`. Die Adresse des einzelnen Rezepts und seine Sicherungskopie
stehen im Rezept.

## Duplikate

Ein Rezept aus einem Buch oder Dokument ist doppelt, wenn es aus derselben Quelle
auf derselben Seite schon eines mit demselben Titel gibt. Eine gemeinsame Seite
reicht, `113` und `"112-113"` etwa. Der Titel wird ohne Groß- und
Kleinschreibung, Leer- und Satzzeichen verglichen. Zwei Rezepte mit verschiedenen
Titeln dürfen auf einer Seite stehen.

Ein Rezept von einer Webseite ist doppelt, wenn seine `adresse` schon in einem
anderen Rezept steht. Verglichen wird ohne `http` oder `https`, `www.`,
Sprungmarke, Zählparameter und Schrägstrich am Ende. Dasselbe Gericht aus zwei
Quellen ist kein Duplikat.

Als `adresse` gilt die, die die Seite selbst als ihre angibt (`canonical`), denn
Druckansicht und Handyfassung nennen dieselbe. Fehlt die Angabe oder zeigt sie
auf eine andere Webseite oder nur die Startseite, gilt die Adresse nach allen
Weiterleitungen.

**Zählparameter** sagen nur, woher jemand kam: alles mit `utm_` am Anfang, dazu
`_ga`, `_gl`, `dclid`, `fbclid`, `gbraid`, `gclid`, `igsh`, `igshid`, `mc_cid`,
`mc_eid`, `msclkid`, `srsltid`, `wbraid` und `yclid`.

## Was hochgeladen wird

Je Rezept, je Quelle und je Bild ein eigenes JSON-Objekt in UTF-8. So lässt sich
ein einzelnes Rezept ersetzen, ohne den Rest noch einmal zu schicken. Ein
Beispiel für alle drei liegt in `beispielordner/hochladen/`, von `hochladen.py`
aus der Rezeptsammlung daneben erzeugt.

Jedes Objekt trägt `formatversion`, die Zahl aus „Markerdatei und
Formatversion“. Daran erkennt der Serverteil ein Objekt, dessen Form er nicht
kennt. Die Markerdatei mit den Namen der Erfasser, `sicherungen/` und Bilder,
die kein Rezept und keine Quelle nennt, werden nicht hochgeladen. Hat die
Rezeptsammlung einen Verstoß, erzeugt `hochladen.py` nichts.

**Rezept:** jedes Feld aus dem Frontmatter unter demselben Namen und mit demselben
Wert, bis auf diese Unterschiede:

| Feld | Im Objekt |
|---|---|
| `sicherung`, `pruefsumme` | fehlen, sie betreffen nur den Ordner auf dem Rechner |
| `seite` | immer Text, auch `"112"` |
| `bilder`, `grundrezepte` | immer eine Liste, notfalls leer |
| `rezepttext` | kommt dazu: der Rezepttext in Markdown, mit `\n` als Zeilenende und ohne Leerraum am Anfang und Ende |

**Quelle:** jedes Feld aus dem Frontmatter unter demselben Namen und mit demselben
Wert. Die Notiz darunter bleibt im Ordner.

In beiden fehlt ein Feld ohne Wert ganz, `null` kommt nicht vor. Ein Datum ist
Text: `"2026-12-20"`.

**Bild:** jedes Bild, das ein Rezept unter `bilder` oder eine Quelle unter `cover`
nennt, einmal.

| Feld | Inhalt |
|---|---|
| `pfad` | der Pfad, unter dem Rezept und Quelle es nennen: `bilder/re-010001-1.jpg` |
| `typ` | `image/jpeg`, `image/png`, `image/gif`, `image/webp` oder `image/avif`, nach dem Inhalt der Datei |
| `daten` | der Inhalt der Datei als Base64, ohne Zeilenumbrüche |

Die Bilddatei ist höchstens 1,49 MB groß, also 1.490.000 Bytes, denn als Text
wächst sie um ein Drittel (ADR 0004).

## Skripte

Python mit Standardbibliothek, aufgerufen mit dem Python des Rechners. Nur
`fotos.py` braucht Pillow und für HEIC dazu pillow-heif, freiwillig wie beim
Volleyball-Plugin (dessen ADR-0005): Fehlt eins, das ein Foto braucht, nennt es
den Befehl zum Installieren und schreibt nichts, auch nicht die übrigen Fotos.
Jedes
nimmt `--wurzel PFAD`; ohne sucht es die Markerdatei ab dem aktuellen Ordner
aufwärts.

| Skript | Was es tut |
|---|---|
| `anlegen.py rezeptsammlung` | legt Markerdatei, README und Ordner einer Rezeptsammlung an, soweit sie fehlen |
| `erfasser.py eintragen --name Erna --nummer 01` | trägt einen neuen Erfasser in die Markerdatei ein; eine Nummer oder einen Namen, den es schon gibt, lehnt es ab |
| `kennung.py rezept --erfasser 01` | gibt die Kennung aus, die dieser Erfasser als nächste vergibt, und schreibt nichts; ebenso `kennung.py quelle` |
| `webseite.py holen --adresse … --nach ORDNER` | holt eine Seite mit Text und Bildern in einen Zwischenordner und nennt ihre strukturierten Rezeptdaten (schema.org als JSON-LD); schreibt nichts in die Rezeptsammlung; Rückgabe 1, wenn die Adresse schon erfasst ist |
| `webseite.py uebernehmen --von ORDNER --kennung re-010003 --bilder 1 3` | legt daraus Sicherungskopie und gewählte Bilder unter der Kennung ab und gibt `adresse`, `sicherung` und `bilder` für das Frontmatter aus |
| `quelle.py buch --titel … --autor … --isbn … --seite 112 --rezept …` | nennt die Quelle, die dieses Buch schon führt, oder „noch keine“ und ähnliche Bücher; passen mehrere Ausgaben, nennt es jede; nennt auch ein anderes Rezept auf derselben Seite; schreibt nichts; Rückgabe 1, wenn dieses Rezept schon erfasst ist |
| `fotos.py aufbereiten FOTO… --nach ORDNER` | legt jedes Foto aufrecht, höchstens 2000 Pixel lang und als JPEG in einen Zwischenordner, auch aus HEIC; `--drehen 270 0` dreht je Foto im Uhrzeigersinn, wenn eine Seite noch quer liegt, ebenso bei `ausschneiden`; die Fotos bleiben unverändert |
| `fotos.py ausschneiden FOTO --rechteck 8 42 94 88 --nach ORDNER/bild-1.jpg` | schneidet ein Bild aus dem Foto, höchstens 2000 Pixel lang, das Rechteck in Prozent der aufrechten Seite: links, oben, rechts, unten; daneben entsteht eine Vorschau mit Rahmen |
| `fotos.py uebernehmen --kennung re-010003 --bilder ORDNER/bild-1.jpg` | legt die Ausschnitte unter der Kennung ab und gibt `bilder` für das Frontmatter aus, mit der Kennung einer Quelle deren `cover` |
| `grundrezept.py suchen --titel "Garam Masala" --quelle qu-010001 --seite 12` | nennt das Rezept, auf das ein Verweis im Rezepttext zeigt, oder den Kandidaten, der noch zu importieren ist; statt Quelle und Seite auch `--adresse` oder `--quelle eigen`; schreibt nichts |
| `rezepttext.py festhalten rezepte/re-010001-….md` | trägt die `pruefsumme` des Rezepttexts ein; passt eine vorhandene nicht mehr, lehnt es ab |
| `hochladen.py schreiben --nach ORDNER` | schreibt jedes Rezept, jede Quelle und jedes Bild in der Form für die App als JSON-Datei in einen neuen Ordner außerhalb der Rezeptsammlung; schickt nichts in die App; bei einem Verstoß, einem zu großen Bild oder einem in anderem Format als den fünf unter „Was hochgeladen wird“ schreibt es nichts |
| `pruefen.py` | prüft Markerdatei, Rezepte und Quellen gegen dieses Datenmodell und nennt jeden Verstoß mit Datei und Feld; Rückgabe 1 bei Verstößen, 2 wenn es nicht prüfen konnte |
| `pruefen.py rezepte/re-010001-….md` | meldet nur die Verstöße dieser Dateien |
