# Die Erschließung eines Rezepts korrigieren

Jeder Erfasser darf das bei jedem Rezept, auch wenn ein anderer es erfasst hat.
Geändert werden nur die Felder aus „Erschließung“ und „Die normalisierte
Zutatenliste“ im Datenmodell. Rezepttext, `pruefsumme` und die Angaben zur Quelle
samt `erfasser` und `erfasst` bleiben, wie sie sind.

## 1. Das Rezept

Such es mit Grep unter `<wurzel>/rezepte/` an Titel oder Kennung. Passen mehrere,
frag, welches. Lies die Datei ganz und prüf sie vorher:

```
<python> "${CLAUDE_PLUGIN_ROOT}/scripts/pruefen.py" --wurzel "<wurzel>" rezepte/<datei>
```

Hat sich der Rezepttext schon geändert, sag das dem Erfasser zuerst: Die frühere
Fassung der Datei findet er in seiner Datensicherung. Die Korrektur geht trotzdem.

Will er den Rezepttext selbst ändern, etwa weniger Salz oder einen Tippfehler, sag
ihm, dass der Text die Abschrift der Quelle bleibt. Was sich in der Erschließung
ausdrücken lässt, etwa eine umgerechnete Menge, schlägst du dort vor.

## 2. Freigabe

Zeig je Feld, was dasteht und was hinkommt, zweisprachige auf Deutsch und
Englisch. Für neue Werte gilt Schritt 3 aus [SKILL.md](SKILL.md), auch für ein
Grundrezept, das dazukommt. Hängt ein anderes Feld daran, etwa `hauptzutaten` an
einer geänderten Zutat, nimm es dazu.

Fertig, wenn der Erfasser jede Änderung freigegeben hat.

## 3. Schreiben und prüfen

Ändere in der Datei nur die freigegebenen Felder, mit Edit statt die Datei neu zu
schreiben, und prüf sie noch einmal wie oben.

Meldet `pruefen.py` jetzt neu einen geänderten Rezepttext, hast du ihn
mitgeändert: Stell den Wortlaut wieder her, den du in Schritt 1 gelesen hast.

Fertig, wenn kein Verstoß dazugekommen ist. Nenn Titel, Kennung und die geänderten
Felder.
