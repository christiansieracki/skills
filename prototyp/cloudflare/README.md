# Prototyp: App bei Cloudflare

Zum Wegwerfen (#92). Eine kleine App mit gemeinsamer Einkaufsliste, Einladung
und Rezepten, dazu Serverteil und Datenbank im kostenlosen Tarif von
Cloudflare (ADR 0004, 0005 unter `docs/adr/kochen/`). Die Fragen stehen in
`docs/offene-punkte.md` unter „Koch-Plugin: Was der Prototyp klären muss“. Der
Code wird nicht weiterverwendet, was bleibt, sind die Antworten als Kommentar
an #85.

Adresse, Nummer der Datenbank, Einladungen und Zugänge stehen in keiner Datei,
die ins Repo kommt: `.lokal/`, `.wrangler/` und `wrangler.jsonc` schließt
`.gitignore` aus, der Zugang des Skripts liegt im Benutzerordner.

Alle Befehle laufen in diesem Ordner.

## Schon geprüft, auf dem Rechner

`node durchlauf.mjs` spielt zwei Geräte und das Skript gegen eine Datenbank
auf diesem Rechner durch: Einladung genau einmal, auch wenn zwei Geräte sie
gleichzeitig einlösen; abgelaufene Einladung; gesperrter Zugang; 100 Haken von
zwei Geräten gleichzeitig, die Hälfte davon verspätet; Hochladen mit 400 KB
und 1,4 MB. Das sagt nichts über Cloudflare und nichts über Handys. Darum geht
es ab hier.

## 1. Konto anlegen

1. Auf dash.cloudflare.com registrieren. **Aufschreiben: Wird eine
   Zahlungskarte verlangt, und an welcher Stelle?** Verlangt der Weg bis
   Abschnitt 2 eine, hier aufhören und das Ergebnis festhalten.
2. Im Dashboard einmal „Workers & Pages“ öffnen, damit es eine kostenlose
   Adresse unter `workers.dev` gibt. Sie steht später in jeder Einladung, also
   keinen Nachnamen hineinnehmen.

## 2. Ausliefern

```powershell
npm install
```

```powershell
npx wrangler login
```

```powershell
node werkzeug.mjs einrichten
```

```powershell
node werkzeug.mjs ausliefern
```

Dann derselbe Durchlauf gegen Cloudflare. Er löscht am Ende seine Einträge und
alle Rezepte, deshalb vor den Handys:

```powershell
node durchlauf.mjs --remote
```

Bilder liegen als Base64-Text in der Datenbank. Als BLOB brauchte ein Bild mit
1,8 MB beim Laden 50 ms Rechenzeit und beim Hochladen 80 ms, weil D1 es als
Liste von Zahlen liefert. Scheitert trotzdem ein Bild mit HTTP 503 oder „exceeded resource limits“, reicht
die Rechenzeit nicht (10 ms je Anfrage). Das ist ein Ergebnis: Bilder müssten
dann woanders liegen als in der Datenbank.

Jetzt einmal messen (Abschnitt 7) und aufschreiben. Sonst lässt sich hinterher
nicht trennen, was der Durchlauf verbraucht hat und was die Handys.

## 3. Einladung und Zugang auf den Handys

Jeder Aufruf gibt eine neue Einladung mit QR-Code im Terminal. Nimm erfundene
Namen, etwa Erna für das iPhone und Paul für Android:

```powershell
node werkzeug.mjs einladen Erna
```

Ganz unten auf der Seite steht „Was dieses Gerät weiß“: ob sie im Browser oder
als installierte App läuft und ob der Zugang im Cookie und im Speicher da ist.
„Kopieren“ legt das für die Notizen in die Zwischenablage.

Auf **iPhone (Safari)** und **Android (Chrome)** jeweils, in dieser Reihenfolge:

**Weg A, erst installieren:**

1. QR-Code scannen, **nicht** einlösen, sondern „Link kopieren“. Die Seite zum
   Startbildschirm hinzufügen und die App von dort öffnen.
2. Den Link in der App einfügen und dort einlösen.
3. App löschen, alle Tabs der Seite schließen, dann die Daten der Website im
   Browser löschen. Auf Android teilen sich Browser und App den Speicher.

**Weg B, erst einlösen:**

4. Neue Einladung, QR-Code scannen, „Hier einlösen“.
5. Denselben QR-Code in einem privaten Tab öffnen und einlösen: muss „schon
   eingelöst“ melden.
6. Zum Startbildschirm hinzufügen und die App von dort öffnen. **Steht bei
   Cookie oder Speicher „ja“?** Dann gilt der Zugang aus dem Browser weiter.
7. Steht bei beiden „nein“: im Browser „Einladung für ein weiteres Gerät“
   antippen, in der App einfügen und einlösen. Das zeigt, ob der Umweg taugt.

**Danach, ohne noch etwas zu löschen:**

8. Handy neu starten. Ist der Zugang noch da, im Browser und in der App?
9. Nach mehr als sieben Tagen ohne Benutzung noch einmal, im Browser und in der
   App. Safari darf den Speicher einer Website nach sieben Tagen löschen.

Aufschreiben: Welcher der beiden Wege ist einfacher zu erklären?

## 4. Gemeinsam abhaken

1. Am besten in der installierten App, die Tabs im Browser geschlossen. Auf
   einem Gerät „Zehn Einträge anlegen“. Nach etwa zehn Sekunden stehen sie
   auf dem anderen.
2. Beide haken gleichzeitig verschiedene Einträge ab.
3. Ein Gerät in den Flugmodus. Dort weiter abhaken, die App schließen, wieder
   öffnen (sie muss auch ohne Netz starten), noch einen Haken setzen. Das andere
   Gerät hakt derweil andere Einträge ab.
4. Flugmodus aus. **Beide Listen müssen gleich sein.** Unter „Meine
   Änderungen“ muss auf jedem Gerät stehen, dass so viele beim Server sind, wie
   getippt wurden, und keine wartet.
5. Dasselbe auf Android noch einmal, während die Seite auch im Browser offen
   ist.

## 5. Rezept hochladen

```powershell
node werkzeug.mjs einladen Erna
```

```powershell
python hochladen.py --einladung "LINK"
```

Danach ohne `--einladung`. Auf beiden Geräten „Rezepte holen“. Zusätzlich ein
Bild knapp unter der Grenze und ein eigenes Foto. Es muss unter 1,49 MB bleiben,
sonst kommt HTTP 413; das Verkleinern übernimmt später das Plugin:

```powershell
python hochladen.py --kennung re-990002 --bild-kb 1500
```

```powershell
python hochladen.py --kennung re-990003 --bild "FOTO.jpg"
```

## 6. Sperren

„Zugänge zeigen“, einen Zugang des anderen Geräts sperren. Es verliert spätestens nach zehn
Sekunden die Liste, und „Rezepte holen“ geht nicht mehr. Im Flugmodus sieht es
seine Liste noch, bis es wieder Netz hat; das ist erwartet.

## 7. Messen

```powershell
node werkzeug.mjs messen
```

Anfragen und Rechenzeit (CPU time) stehen im Dashboard beim Worker
`koch-prototyp` unter „Metrics“. Der kostenlose Tarif, nachgelesen am
26.12.2026:

| Was | Grenze | Bekannt |
|---|---|---|
| Anfragen | 100.000 am Tag, Dateien der App zählen nicht | offene Liste: 360 je Stunde und Gerät |
| Rechenzeit | 10 ms je Anfrage | Liste 1 ms; Bild mit 1,4 MB laden 3 ms, hochladen 13 ms (gemessen am 26.12.2026) |
| gelesene Zeilen | 5 Mio. am Tag | Nachfrage ohne Neues: 3 |
| geschriebene Zeilen | 100.000 am Tag | steht auf jedem Gerät unter „Verbraucht“ |
| Platz | 500 MB je Datenbank, 5 GB im Konto | Bilder zählen mit ihrer Größe |

## 8. Ergebnisse und Aufräumen

1. Ergebnisse als Kommentar an #85, ohne Adresse und Einladungen. ADR 0004
   ergänzen; hält es nicht, ADR 0004 und #85 auf private GitHub-Repos
   nachziehen.
2. Den Punkt „Koch-Plugin: Was der Prototyp klären muss“ aus
   `docs/offene-punkte.md` nehmen.
3. Bei Cloudflare löschen, erst die App, dann die Datenbank:

   ```powershell
   npx wrangler delete
   ```

   ```powershell
   npx wrangler d1 delete koch-prototyp
   ```

4. `.koch-prototyp-zugang.json` im Benutzerordner und diesen Ordner löschen.
