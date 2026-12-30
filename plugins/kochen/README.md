# kochen

Eine Rezeptsammlung für mehrere Haushalte. Erfasser importieren Rezepte
wortgetreu aus Büchern, Webseiten und dem eigenen Kopf, Claude stellt eine
zweisprachige Erschließung daneben, und die Haushalte planen, kochen und
kaufen mit einer App, die eine Kopie derselben Sammlung zeigt.

Bisher kann das Plugin eine Rezeptsammlung anlegen und prüfen, Erfasser
eintragen und eigene Rezepte aus Stichpunkten oder einem Diktat aufnehmen. Der
Import aus Webseiten und Fotos, der Speiseplan und das Hochladen in die App
folgen.

## Einrichten

```
/plugin marketplace add christiansieracki/skills
/plugin install kochen@christiansieracki-skills
```

## Inhalt

| Pfad | Inhalt |
|---|---|
| `skills/kochen-rezeptimport/` | Nimmt ein eigenes Rezept auf, stellt die Erschließung daneben und legt es nach der Freigabe an |
| `referenzen/glossary.md` | Die Fachsprache: Rezept, Rezeptsammlung, Erfasser, Erschließung, Haushalt, … |
| `referenzen/DATENMODELL.md` | Maßgeblich für die Rezeptsammlung: Ordner, Markerdatei, Rezept, Quelle, Kennung |
| `scripts/anlegen.py` | Legt eine Rezeptsammlung mit Markerdatei und Startstruktur an |
| `scripts/erfasser.py` | Trägt einen neuen Erfasser mit Namen und Nummer ein |
| `scripts/kennung.py` | Gibt die nächste Kennung eines Erfassers aus |
| `scripts/pruefen.py` | Prüft eine Rezeptsammlung gegen das Datenmodell |

Die Entscheidungen stehen im Repo unter `docs/adr/kochen/`.

## Tests

```
python -m unittest discover -s plugins/kochen/tests
```

Die Tests bauen sich eine künstliche Rezeptsammlung im Temp-Verzeichnis und
rufen die Skripte über die Kommandozeile auf.
