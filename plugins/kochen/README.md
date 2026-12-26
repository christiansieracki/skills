# kochen

Eine Rezeptsammlung für mehrere Haushalte. Erfasser importieren Rezepte
wortgetreu aus Büchern, Webseiten und dem eigenen Kopf, Claude stellt eine
zweisprachige Erschließung daneben, und die Haushalte planen, kochen und
kaufen mit einer App, die eine Kopie derselben Sammlung zeigt.

Bisher kann das Plugin eine Rezeptsammlung anlegen und gegen das Datenmodell
prüfen. Die Skills für Import und Speiseplan und das Hochladen in die App
folgen.

## Einrichten

```
/plugin marketplace add christiansieracki/skills
/plugin install kochen@christiansieracki-skills
```

## Inhalt

| Pfad | Inhalt |
|---|---|
| `referenzen/glossary.md` | Die Fachsprache: Rezept, Rezeptsammlung, Erfasser, Erschließung, Haushalt, … |
| `referenzen/DATENMODELL.md` | Maßgeblich für die Rezeptsammlung: Ordner, Markerdatei, Rezept, Quelle, Kennung |
| `scripts/anlegen.py` | Legt eine Rezeptsammlung mit Markerdatei und Startstruktur an |
| `scripts/pruefen.py` | Prüft eine Rezeptsammlung gegen das Datenmodell |

Die Entscheidungen stehen im Repo unter `docs/adr/kochen/`.

## Tests

```
python -m unittest discover -s plugins/kochen/tests
```

Die Tests bauen sich eine künstliche Rezeptsammlung im Temp-Verzeichnis und
rufen die Skripte über die Kommandozeile auf.
