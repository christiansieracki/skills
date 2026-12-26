# Einladung statt Konto

Niemand legt für die App ein Konto an, und es gibt kein Passwort. Eine Person
bekommt eine Einladung, einen Link oder QR-Code, der einmal gilt und nach
sieben Tagen verfällt. Das Gerät, das sie einlöst, hat danach einen Zugang, und
jeder Zugang lässt sich einzeln sperren. So weiß die App, wer abhakt und
bewertet, und wer nur kochen will, muss sich nirgends anmelden.

## Considered Options

- **Microsoft-Konto.** So war es geplant, solange die Daten auf OneDrive lagen.
  Entfällt mit ADR 0004.
- **Code per Mail.** Verworfen: braucht einen Dienst, der Mails verschickt, und
  jede Person müsste eine Adresse angeben.
- **Die fertige Anmeldung von Cloudflare (Access).** Verworfen: verlangt schon
  im kostenlosen Tarif Zahlungsdaten, und spätestens nach einem Monat müsste
  sich jede Person neu anmelden.
- **Ein Link für den ganzen Haushalt.** Verworfen: Bei einem verlorenen Handy
  müssten alle neu eingerichtet werden, und wer bewertet, wäre nur behauptet.

## Consequences

- Wer eine Einladung vor der gemeinten Person einlöst, ist drin. Deshalb gilt
  sie nur einmal, und der Haushalt sieht alle seine Zugänge.
- Hat ein Haushalt keinen Zugang mehr, hilft nur der Betreiber.
- Das Plugin bekommt ebenfalls einen Zugang. Was es damit darf, hängt an zwei
  getrennten Rechten: für seinen Haushalt planen und als Erfasser hochladen.
