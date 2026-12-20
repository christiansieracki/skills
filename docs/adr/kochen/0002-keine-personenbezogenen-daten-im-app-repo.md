# Im App-Repo stehen keine personenbezogenen Daten

Das Repo der Koch-App ist öffentlich, weil GitHub Pages es so kostenlos
ausliefert. Deshalb steht darin nichts, was einer Person oder dem Haushalt
gehört: keine Anmeldedaten, Passwörter, Tokens oder Schlüssel, keine Namen,
Mailadressen oder Microsoft-Konten der Personen in den Haushalten und keine
Freigabelinks, weder zur Rezeptsammlung noch zu den Daten eines Haushalts. Öffentlich ist nur der Code und die
Kennung der Entra-Registrierung. Diese Kennung ist bei einer App im Browser
kein Geheimnis, eine solche App hat auch keinen geheimen Schlüssel.

Alles, was einen Haushalt beschreibt, liegt bei seinen Daten auf OneDrive.
Die beiden Links, die ein Gerät braucht, um Rezeptsammlung und Haushalt zu
finden, gibt die Person beim ersten Start ein, per QR-Code oder Einfügen, und
sie bleiben auf dem Gerät. Testdaten im App-Repo sind erfunden.

## Considered Options

- **Privates Repo mit Hosting bei Cloudflare Pages oder Netlify.** Verworfen:
  Ein privates Repo schützt nur, solange niemand es öffentlich stellt. Die
  Regel „nichts Persönliches ins Repo“ schützt auch dann.
