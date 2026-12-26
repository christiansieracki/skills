# Die App bringt Serverteil und Datenbank mit, bei Cloudflare

App, Serverteil und Datenbank liegen an einem Ort bei Cloudflare, im
kostenlosen Tarif. Was ein Haushalt in der App erzeugt, also Speiseplan,
Einkaufsliste, Kochprotokoll, Personen, Mahlzeiten und Grundvorrat, liegt nur
in dieser Datenbank, ebenso die Vormerkungen. Die Rezeptsammlung bleibt
dagegen ein Ordner mit Dateien beim Erfasser und ist dort maßgeblich. Das
Plugin lädt nach jedem Import eine Kopie hoch, und nur das, was die App zeigt:
Rezepte mit Erschließung, Quellen und Bilder. Sicherungskopien von Webseiten
und ganze PDFs bleiben auf dem Rechner.

Der Serverteil kennt jede Person und kann deshalb Haushalte trennen und
gleichzeitige Änderungen zusammenführen, ohne dass die App Dateistände
vergleicht. Und verschwindet der Anbieter, sind die Rezepte noch da.

Belegt sind bisher nur die Grenzen des Tarifs, nicht der Betrieb. Das klärt der
Prototyp (#92). Scheitert er, sind private GitHub-Repos der Ausweichweg.

## Considered Options

- **Ohne Server über Microsoft Graph auf dem OneDrive jedes Haushalts.** So war
  es am 20.12.2026 geplant. Verworfen: Schon die Registrierung der App braucht
  ein Verzeichnis bei Microsoft, das der Betreiber nur als bezahltes Angebot
  fand.
- **Private GitHub-Repos, gelesen und geschrieben über Schlüssel im QR-Code.**
  Hätte das Dateimodell gelassen, wie es war. Verworfen: Alle in einem Haushalt
  teilen einen Schlüssel, wer abhakt, ist nur behauptet, und gelöschte Fotos
  bleiben in der Geschichte des Repos.
- **Supabase oder Firebase.** Verworfen: Supabase hält ein kostenloses Projekt
  nach einer Woche ohne Nutzung an und sichert nichts, Firebase verlangt für
  Fotos den Bezahltarif.
- **PocketBase auf einem gemieteten Server.** Verworfen: kostet ab dem ersten
  Tag etwa 2 bis 6 € im Monat, und der Hersteller rät bei wichtigen Anwendungen
  noch ab.
- **Eine Datenbank nur auf den Geräten, die sich abgleichen.** Verworfen: Die
  Dienste dafür sind nur für drei Personen kostenlos oder kennen keine Rechte.

## Consequences

- Die Grenzen des kostenlosen Tarifs gehören zu jeder Entwurfsentscheidung:
  100.000 Anfragen am Tag, 500 MB je Datenbank, 2 MB je Eintrag. Deshalb
  werden Fotos vor dem Hochladen verkleinert, und die Einkaufsliste fragt nur
  nach Neuem, solange sie offen ist. Die nächste Stufe kostet mindestens 5 $ im
  Monat und braucht keinen Umbau.
- Die Daten aller Haushalte liegen im Konto des Betreibers, der sie technisch
  einsehen kann. Er sagt es den Haushalten vorher, und jeder kann seine Daten
  herunterladen und löschen lassen.
- Cloudflare dreht die Datenbank im kostenlosen Tarif nur sieben Tage zurück.
  Das Plugin legt deshalb Datensicherungen beim Betreiber ab.
- Den Index je Erfasser gibt es nicht mehr. Er war nötig, solange die App nur
  Dateien lesen konnte.
- Zugänge hängen an der Adresse der App. Zieht sie um, etwa auf eine eigene
  Domain, muss jedes Gerät neu eingeladen werden.
