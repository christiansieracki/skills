# kochen

Eine Rezeptsammlung für mehrere Haushalte. Erfasser importieren Rezepte
wortgetreu aus Büchern, Webseiten und dem eigenen Kopf, Claude stellt eine
zweisprachige Erschließung daneben, und die Haushalte planen, kochen und
kaufen mit einer App, die aus derselben Sammlung liest.

Bisher kann das Plugin Rezeptsammlung und Haushalt anlegen und gegen das
Datenmodell prüfen. Die Skills für Import und Speiseplan folgen.

## Einrichten

```
/plugin marketplace add christiansieracki/skills
/plugin install kochen@christiansieracki-skills
```

## Inhalt

| Pfad | Inhalt |
|---|---|
| `referenzen/glossary.md` | Die Fachsprache: Rezept, Rezeptsammlung, Erfasser, Erschließung, Haushalt, … |
| `referenzen/DATENMODELL.md` | Maßgeblich für Plugin und App: Ordner, Markerdateien, Rezept, Quelle, Kennung |
| `scripts/anlegen.py` | Legt eine Rezeptsammlung oder einen Haushalt mit Markerdatei und Startstruktur an |
| `scripts/pruefen.py` | Prüft eine Rezeptsammlung oder einen Haushalt gegen das Datenmodell |

Die Entscheidungen stehen im Repo unter `docs/adr/kochen/`.

## Tests

```
python -m unittest discover -s plugins/kochen/tests
```

Die Tests bauen sich eine künstliche Rezeptsammlung und einen Haushalt im
Temp-Verzeichnis und rufen die Skripte über die Kommandozeile auf.
