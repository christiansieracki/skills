# Beispielordner

Eine erfundene Rezeptsammlung und das, was das Plugin daraus in die App
hochlädt. Plugin und App testen gegen denselben Stand, das App-Repo übernimmt
beide Ordner.

| Ordner | Inhalt |
|---|---|
| `rezeptsammlung/` | Rezeptsammlung nach `referenzen/DATENMODELL.md`, von Hand gepflegt |
| `hochladen/` | Je Rezept, Quelle und Bild eine JSON-Datei, erzeugt von `scripts/hochladen.py`, nie von Hand geändert |

Alles hier ist erfunden (ADR 0002): keine echten Namen, Mailadressen oder Links
und keine Rezepte aus gekauften Büchern. Damit das auf den ersten Blick zu sehen
ist, tragen Personen, Verlage und Quellen „Beispiel“, „Erfunden“, „Example“ oder
„Invented“ im Namen, und Adressen liegen unter `example.com`.

## Was die Tests der App hier finden

- Mehl, Milch und Ei stehen in einem deutschen und einem englischen Rezept in
  derselben Einheit und lassen sich zusammenzählen, im Rezepttext einmal in
  Gramm und einmal in Cups.
- Zwiebeln stehen einmal in `stueck` und einmal in `g`. Sie lassen sich nicht
  zusammenzählen.
- Öl kommt mit und ohne Menge vor, Salz nur ohne.
- Das Kichererbsencurry verweist auf das Grundrezept Currypulver.
- Es gibt Rezepte aus Buch, Webseite und Dokument und ein eigenes, mit zwei
  Bildern, einem und keinem.

## Erneuern

Nach einer Änderung an `rezeptsammlung/` oder am Datenmodell `hochladen/`
löschen und neu erzeugen, vom Ordner des Plugins aus:

```
python scripts/pruefen.py --wurzel beispielordner/rezeptsammlung
python scripts/hochladen.py schreiben --wurzel beispielordner/rezeptsammlung --nach beispielordner/hochladen
```

`tests/test_beispielordner.py` schlägt fehl, solange eines von beiden veraltet
ist. Hat sich `hochladen/` geändert, braucht das App-Repo den neuen Stand.
