---
name: kochen-rezeptimport
description: Legt ein Rezept in der Rezeptsammlung an, von einer Webseite, aus Fotos von Kochbuchseiten oder ein eigenes aus Stichpunkten oder einem Diktat, mit Quelle, Kennung, zweisprachiger Erschließung und normalisierter Zutatenliste, verknüpft Grundrezepte, korrigiert die Erschließung vorhandener Rezepte und trägt neue Erfasser ein. Use when the user gives the URL of a recipe to import, photographs or screenshots cookbook pages, dictates or jots down a recipe from memory, wants to add or save a recipe to the Rezeptsammlung, wants to correct times, ingredients, tags or other details of a recipe already in it, or wants to register a new Erfasser.
---

# Rezeptimport

Ein Erfasser nennt die Adresse eines Rezepts, fotografiert es im Kochbuch oder
sagt eines an, daraus wird eine Datei unter `rezepte/`, die `pruefen.py` besteht.
Geschrieben wird erst nach der Freigabe, denn der **Rezepttext** ändert sich
danach nie mehr.

**Will der Erfasser ein vorhandenes Rezept korrigieren,** mach Schritt 1 und lies
dann [korrektur.md](korrektur.md) neben dieser Datei; sie ersetzt die Schritte 2
bis 5.

Kommt der Erfasser mit einem PDF, sag ihm, dass dieser Import noch fehlt. Als
eigenes Rezept angelegt verlöre es seine Quelle.

## 1. Rezeptsammlung und Erfasser

`<python>` heißt `python3`, unter Windows `python`. Schlägt der eine fehl,
nimm den anderen. `<wurzel>` ist der Ordner der Rezeptsammlung; jedes Skript
bekommt ihn als `--wurzel "<wurzel>"`.

1. `<python> "${CLAUDE_PLUGIN_ROOT}/scripts/pruefen.py"` nennt die Wurzel und was
   gerade nicht stimmt. Findet es keine Rezeptsammlung, frag, wo sie liegt.
   Gibt es noch keine, frag, wo sie hinsoll, und leg sie dort an:
   `<python> "${CLAUDE_PLUGIN_ROOT}/scripts/anlegen.py" rezeptsammlung --wurzel "<wurzel>"`
2. `${CLAUDE_PLUGIN_ROOT}/referenzen/DATENMODELL.md` lesen. Dort steht, welche
   Felder ein Rezept hat, was hineindarf und wie Frontmatter geschrieben wird.
3. Die Erfasser stehen in `<wurzel>/rezeptsammlung.json`. Ist es genau einer,
   ist er es. Sind es mehrere und das Gespräch sagt nicht, wer erfasst, frag.

Nennt `pruefen.py` einen Verstoß in `rezeptsammlung.json` oder eine zu neue
Formatversion, klär das zuerst mit dem Erfasser: Vorher gibt es keine Kennung,
und die Arbeit bis dahin wäre umsonst. Verstöße in Rezepten und Quellen halten
nichts auf, die nennst du am Ende.

Fertig, wenn Wurzel und Erfassernummer feststehen und die Markerdatei ohne
Verstoß ist.

### Einen Erfasser eintragen

Wer noch nicht in der Liste steht, bekommt einen Eintrag. Frag nach dem Namen,
schlag die nächste freie Nummer vor, der erste bekommt `01`, und trag ihn nach
dem Ja ein:

```
<python> "${CLAUDE_PLUGIN_ROOT}/scripts/erfasser.py" eintragen --name "<name>" --nummer <nn> --wurzel "<wurzel>"
```

Eine Nummer oder ein Name, den es schon gibt, wird abgelehnt, und die Meldung
nennt, wer eingetragen ist. Die Nummer steckt danach in jeder Kennung dieses
Erfassers und bleibt deshalb, wie sie ist.

## 2. Rezepttext

**Von einer Webseite:** Lies [webseite.md](webseite.md) neben dieser Datei, bevor
du die Adresse abrufst. Dort steht, wie du die Seite holst, was als Rezepttext
gilt und was in den Schritten 4 und 5 dazukommt.

**Aus einem Buch:** Lies [buch.md](buch.md) neben dieser Datei, bevor du die Fotos
öffnest. Dort steht, wie sie lesbar werden, wie du das Buch wiedererkennst und
was in den Schritten 4 und 5 dazukommt.

**Ein eigenes Rezept**, `quelle: eigen`: Die Quelle ist der Erfasser selbst. Der
Rezepttext ist, was er gesagt hat, in seiner Sprache und mit seinen Mengen und
Einheiten: „ein Becher Sahne“ bleibt ein Becher.

- Du darfst ordnen: Überschrift, Zutaten, Schritte in der Reihenfolge des
  Kochens. Füllwörter, Versprecher und Selbstkorrekturen fallen weg, es gilt
  das zuletzt Gesagte.
- Jeder Schritt, jede Zutat und jede Zahl darin kommt vom Erfasser. Was dir
  fehlt oder seltsam vorkommt, wird eine Frage in Schritt 4.

## 3. Erschließung

Alle Felder aus „Erschließung“ und „Die normalisierte Zutatenliste“ im
Datenmodell. So kommst du zu den Werten:

**Erst nachsehen, wie es schon heißt.** Such jede Zutat, Küche und jedes
Schlagwort mit Grep in `<wurzel>/rezepte/`, auch mit einem Synonym (Sahne,
Schlagsahne, Rahm), und übernimm Schreibweise und Einheit, die es schon gibt.

**Umrechnen ist deine Schätzung**, bei Löffeln nach der Zutat: ein EL Mehl wiegt
etwa 10 g, ein EL Zucker etwa 15 g. Nennt das Rezept keine Menge, ist das nur
beim Würzen und Einfetten „nach Bedarf“. Bei allem anderen fehlt sie,
und du fragst danach.

**Die Zeiten** nimmst du, wie die Quelle sie nennt, sonst rechnest du sie aus den
Schritten zusammen.

**Verweise auf Grundrezepte.** Such im Rezepttext jede Stelle, die für eine Zutat
oder einen Schritt auf ein anderes Rezept zeigt: „Garam Masala, siehe Seite 12“,
„1 batch pizza dough (see recipe)“, „mein Pizzateig“. Je Verweis ein Aufruf:

```
<python> "${CLAUDE_PLUGIN_ROOT}/scripts/grundrezept.py" suchen --titel "<titel>" --quelle <kennung> --seite <seite> --wurzel "<wurzel>"
```

`--quelle` ist die Quelle, in der das Grundrezept steht, meist die dieses Rezepts,
bei einem eigenen Grundrezept `eigen`. Nennt der Verweis keine Seite, fällt
`--seite` weg. Auf einer Webseite steht statt beidem `--adresse "<adresse>"`,
das ganze Ziel des Links aus `<zwischen>/seite.html`; ohne Link bleibt es bei
`--quelle`. Hat die Quelle noch keine Kennung, ist jeder Verweis auf sie ein
Kandidat, ohne Aufruf.

| Zeile | Was du tust |
|---|---|
| „Grundrezept“ | Die Kennung kommt unter `grundrezepte`. Sagt der Erfasser „mein“ und trägt sie die Nummer eines anderen, wird es eine Frage bei der Freigabe. |
| „Vielleicht“ | Lies die genannte Datei. Ist es das gemeinte Rezept, kommt seine Kennung unter `grundrezepte`, und die Zeile „Kandidat“ entfällt. Im Zweifel wird es eine Frage bei der Freigabe. |
| „Kandidat“ | Merk ihn dir mit Quelle und Seite für den Schluss. |

Die Zutat selbst bleibt in der Zutatenliste, auch wenn sie ein Grundrezept hat.

Fertig, wenn jeder Verweis im Rezepttext eine Kennung hat oder Kandidat ist.

## 4. Freigabe

Zeig alles auf einmal, bevor etwas geschrieben wird:

1. den Rezepttext, wie er in der Datei stehen wird
2. die Portionen und die Erschließung: Küche, Gerichtart, Hauptzutaten, Aufwand,
   Zeiten und Schlagworte, die zweisprachigen auf Deutsch und Englisch
3. die Zutatenliste als Tabelle: im Rezept, deutsch, englisch, Menge und Einheit
4. die Grundrezepte mit Titel und Kennung und die Kandidaten
5. wer als Erfasser eingetragen wird
6. die offenen Fragen, jede mit deiner empfohlenen Antwort. Die Portionen
   gehören dazu, wenn das Rezept sie nicht nennt. Was du geschätzt hast,
   steht hier als Schätzung.

Sag dazu, dass der Rezepttext danach feststeht und die Erschließung sich
später korrigieren lässt. Antwortet der Erfasser auf eine Frage zu einem eigenen
Rezept, gehört die Antwort in den Rezepttext, denn auch sie kommt von ihm. Zeig
dann den geänderten Rezepttext noch einmal.

Fertig, wenn keine Frage offen ist und er den Rezepttext in genau dem Wortlaut
freigegeben hat, der in die Datei kommt.

## 5. Schreiben und prüfen

Bei einer Webseite und bei einem Buch gilt dazu die Reihenfolge unter
„Schreiben“ in `webseite.md` und `buch.md`.

1. Die Kennung unmittelbar vor dem Schreiben holen, für jedes Rezept neu:

   ```
   <python> "${CLAUDE_PLUGIN_ROOT}/scripts/kennung.py" rezept --erfasser <nn> --wurzel "<wurzel>"
   ```

   Kommt keine, nennt die Meldung den Grund. Dann wird nichts geschrieben.
2. Die Datei `<wurzel>/rezepte/<kennung>-<titel>.md` in UTF-8 anlegen, der Titel klein,
   mit Bindestrichen und ohne Umlaute: `re-010003-omas-kaesekuchen.md`. Bei
   `quelle: eigen` stehen `seite`, `adresse` und `sicherung` nicht da.
3. Den Rezepttext festhalten. Das trägt die `pruefsumme` ein, die du beim Anlegen
   weglässt:

   ```
   <python> "${CLAUDE_PLUGIN_ROOT}/scripts/rezepttext.py" festhalten rezepte/<datei> --wurzel "<wurzel>"
   ```
4. `<python> "${CLAUDE_PLUGIN_ROOT}/scripts/pruefen.py" --wurzel "<wurzel>" rezepte/<datei>`

   Einen Verstoß behebst du im Frontmatter; der freigegebene Rezepttext bleibt,
   wie er ist.
5. Nachsehen, welche Rezepte schon auf dieses verweisen: mit Grep in
   `<wurzel>/rezepte/` nach seinem Titel, bei einem Buch auch nach seiner Seite.
   Verweist ein Rezepttext darauf und fehlt die neue Kennung unter den
   `grundrezepte` dieser Datei, schlag vor, sie nach [korrektur.md](korrektur.md)
   nachzutragen.

Fertig, wenn „Keine Verstöße“ dasteht und jede Fundstelle aus 5 angesehen ist.

Zum Schluss nennst du:

- Titel, Kennung und Datei
- jeden Kandidaten mit Quelle und Seite oder Adresse, als Vorschlag für den
  nächsten Import
- die Verstöße in anderen Dateien aus Schritt 1, ohne sie zu ändern
