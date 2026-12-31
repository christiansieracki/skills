# Die Erschließung eines Rezepts korrigieren

Was geändert werden darf und von wem, steht im Datenmodell unter „Erschließung“.

## 1. Das Rezept

Such es mit Grep unter `<wurzel>/rezepte/` an Titel oder Kennung. Passen mehrere,
frag, welches. Lies die Datei ganz und prüf sie vorher:

```
<python> "${CLAUDE_PLUGIN_ROOT}/scripts/pruefen.py" --wurzel "<wurzel>" rezepte/<datei>
```

- Fehlt die `pruefsumme`, halte den Rezepttext zuerst fest, wie in Schritt 5 von
  [SKILL.md](SKILL.md). Sonst fiele nicht auf, wenn du ihn mitänderst.
- Hat sich der Rezepttext schon geändert, sag das dem Erfasser. Der Wortlaut von
  damals steht in einer früheren Fassung der Datei, wenn er eine hat, sonst in der
  Quelle oder bei einer Webseite in der Sicherungskopie. Korrigier erst, wenn er
  wieder dasteht.

Will er den Rezepttext selbst ändern, etwa weniger Salz oder einen Tippfehler, sag
ihm, dass der Text die Abschrift der Quelle bleibt. Was sich in der Erschließung
ausdrücken lässt, etwa eine umgerechnete Menge, schlägst du dort vor.

Fertig, wenn die Datei feststeht und `pruefen.py` keinen Verstoß an `pruefsumme`
oder Rezepttext nennt.

## 2. Freigabe

Zeig je Feld, was dasteht und was hinkommt, zweisprachige auf Deutsch und
Englisch. Für neue Werte gilt Schritt 3 aus [SKILL.md](SKILL.md), auch für ein
Grundrezept, das dazukommt. Das Ziel eines Links steht hier in der Sicherungskopie
`<wurzel>/sicherungen/<kennung>.html`. Hängt ein anderes Feld daran, etwa
`hauptzutaten` an einer geänderten Zutat, nimm es dazu.

Fertig, wenn der Erfasser jede Änderung freigegeben hat.

## 3. Schreiben und prüfen

Ändere in der Datei nur die freigegebenen Felder, mit Edit statt die Datei neu zu
schreiben, und prüf sie noch einmal wie oben.

Meldet `pruefen.py` jetzt neu einen geänderten Rezepttext, hast du ihn
mitgeändert: Stell den Wortlaut wieder her, den du in Schritt 1 gelesen hast.

Fertig, wenn kein Verstoß dazugekommen ist. Nenn Titel, Kennung, die geänderten
Felder und jeden Kandidaten mit Quelle und Seite oder Adresse.
