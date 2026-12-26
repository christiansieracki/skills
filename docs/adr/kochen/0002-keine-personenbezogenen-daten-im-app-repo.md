# Im App-Repo stehen keine personenbezogenen Daten

Das Repo der Koch-App ist privat, wird aber behandelt, als wäre es öffentlich.
Darin steht nichts, was einer Person oder einem Haushalt gehört: keine
Passwörter, Schlüssel, Einladungen oder Zugänge, keine Namen oder Mailadressen
und keine Rezepte aus gekauften Büchern. Ein privates Repo schützt nur, solange
niemand es öffentlich stellt oder teilt; diese Regel schützt auch dann.

Was einen Haushalt beschreibt, liegt in der Datenbank der App. Schlüssel, die
der Serverteil braucht, stehen in den Einstellungen beim Anbieter. Testdaten im
Repo sind erfunden.

## Considered Options

- **Öffentliches Repo über GitHub Pages.** So war es geplant, weil GitHub Pages
  eine App nur aus einem öffentlichen Repo kostenlos ausliefert. Entfällt, seit
  Cloudflare sie ausliefert (ADR 0004).
- **Sich auf das private Repo verlassen und echte Daten zum Testen einchecken.**
  Verworfen: Was einmal in der Geschichte eines Repos steht, bekommt man kaum
  wieder heraus.
