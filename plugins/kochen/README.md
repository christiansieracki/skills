# kochen

Eine Rezeptsammlung für mehrere Haushalte. Erfasser importieren Rezepte
wortgetreu aus Büchern, Webseiten und dem eigenen Kopf, Claude stellt eine
zweisprachige Erschließung daneben, und die Haushalte planen, kochen und
kaufen mit einer App, die eine Kopie derselben Sammlung zeigt.

Bisher kann das Plugin eine Rezeptsammlung anlegen und prüfen, Erfasser
eintragen, Rezepte von Webseiten und aus Fotos von Kochbuchseiten importieren und
eigene Rezepte aus Stichpunkten oder einem Diktat aufnehmen. Verweise auf
Grundrezepte verknüpft es, und die Erschließung lässt sich später korrigieren. Der Speiseplan und
das Hochladen in die App folgen.

## Einrichten

```
/plugin marketplace add christiansieracki/skills
/plugin install kochen@christiansieracki-skills
```

Alles läuft mit Python ohne Zusatzpakete, nur der Import aus Fotos braucht
Pillow und für HEIC vom iPhone dazu pillow-heif:

```
python -m pip install Pillow pillow-heif
```

## Inhalt

| Pfad | Inhalt |
|---|---|
| `skills/kochen-rezeptimport/` | Nimmt ein Rezept von einer Webseite, aus Fotos von Buchseiten oder ein eigenes auf, stellt die Erschließung daneben und legt es nach der Freigabe an; korrigiert die Erschließung vorhandener Rezepte |
| `referenzen/glossary.md` | Die Fachsprache: Rezept, Rezeptsammlung, Erfasser, Erschließung, Haushalt, … |
| `referenzen/DATENMODELL.md` | Maßgeblich für die Rezeptsammlung: Ordner, Markerdatei, Rezept, Quelle, Kennung |
| `scripts/anlegen.py` | Legt eine Rezeptsammlung mit Markerdatei und Startstruktur an |
| `scripts/erfasser.py` | Trägt einen neuen Erfasser mit Namen und Nummer ein |
| `scripts/kennung.py` | Gibt die nächste Kennung eines Erfassers aus, für ein Rezept oder eine Quelle |
| `scripts/webseite.py` | Holt eine Rezeptseite mit Text, strukturierten Rezeptdaten und Bildern, erkennt eine schon erfasste Adresse und legt Sicherungskopie und Bilder ab |
| `scripts/quelle.py` | Erkennt ein schon geführtes Buch an ISBN oder Titel und Autor und ein Rezept, das von derselben Seite schon erfasst ist |
| `scripts/fotos.py` | Macht Fotos von Buchseiten lesbar, schneidet Bilder und Cover aus und legt sie ab |
| `scripts/grundrezept.py` | Findet das Grundrezept, auf das ein Rezepttext verweist, oder nennt es als Kandidaten |
| `scripts/rezepttext.py` | Hält den freigegebenen Rezepttext mit einer Prüfsumme fest |
| `scripts/hochladen.py` | Bringt Rezepte, Quellen und Bilder in die Form, in der sie in die App hochgeladen werden; das Hochladen selbst folgt |
| `scripts/pruefen.py` | Prüft eine Rezeptsammlung gegen das Datenmodell |
| `beispielordner/` | Eine erfundene Rezeptsammlung und was daraus hochgeladen wird, die gemeinsame Testgrundlage für Plugin und App |

Die Entscheidungen stehen im Repo unter `docs/adr/kochen/`.

## Tests

```
python -m unittest discover -s plugins/kochen/tests
```

Die Tests bauen sich eine künstliche Rezeptsammlung im Temp-Verzeichnis und
rufen die Skripte über die Kommandozeile auf. Webseiten liefert dabei ein
kleiner Server auf dem eigenen Rechner, ein Netz braucht es nicht. Fotos entstehen
beim Lauf; ohne Pillow oder pillow-heif werden diese Tests übersprungen.
`test_beispielordner.py` hält den `beispielordner/` gültig.
