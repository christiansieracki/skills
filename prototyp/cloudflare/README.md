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
und 1,9 MB. Das sagt nichts über Cloudflare und nichts über Handys. Darum geht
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

Scheitert dabei ein Bild mit HTTP 503 oder „exceeded resource limits“, reicht
die Rechenzeit nicht (10 ms je Anfrage). Das ist ein Ergebnis: Bilder müssten
dann woanders liegen als in der Datenbank.

## 3. Einladung und Zugang auf den Handys

Je Gerät eine Einladung, der QR-Code erscheint im Terminal:

```powershell
node werkzeug.mjs einladen iPhone
```

Ganz unten auf der Seite steht „Was dieses Gerät weiß“: ob sie im Browser oder
als installierte App läuft und ob der Zugang im Cookie und im Speicher da ist.
„Kopieren“ legt das für die Notizen in die Zwischenablage.

Auf **iPhone (Safari)** und **Android (Chrome)** jeweils:

1. QR-Code scannen, „Hier einlösen“. Denselben Code noch einmal auf dem
   anderen Gerät einlösen: muss „schon eingelöst“ melden.
2. Zum Startbildschirm hinzufügen und die App von dort öffnen. **Steht bei
   Cookie oder Speicher „ja“?** Dann gilt der Zugang aus dem Browser weiter.
3. Steht bei beiden „nein“: im Browser „Einladung für ein weiteres Gerät“
   antippen, in der installierten App einfügen und einlösen. Das zeigt, ob der
   Umweg taugt.
4. App löschen, die Daten der Website im Browser löschen, neue Einladung. Jetzt
   erst installieren, ohne einzulösen, dann in der App einlösen. **Welcher der
   beiden Wege ist einfacher?**
5. Handy neu starten, App öffnen: Ist der Zugang noch da?
6. Nach mehr als sieben Tagen ohne Benutzung noch einmal, im Browser und in der
   App. Safari darf den Speicher einer Website nach sieben Tagen löschen.

## 4. Gemeinsam abhaken

1. Auf einem Gerät „Zehn Einträge anlegen“. Nach etwa zehn Sekunden stehen sie
   auf dem anderen.
2. Beide haken gleichzeitig verschiedene Einträge ab.
3. Ein Gerät in den Flugmodus. Dort weiter abhaken, die App schließen, wieder
   öffnen (sie muss auch ohne Netz starten), noch einen Haken setzen. Das andere
   Gerät hakt derweil andere Einträge ab.
4. Flugmodus aus. **Beide Listen müssen gleich sein.** Unter „Meine
   Änderungen“ muss auf jedem Gerät stehen, dass so viele beim Server sind, wie
   getippt wurden, und keine wartet.

## 5. Rezept hochladen

```powershell
node werkzeug.mjs einladen Skript
```

```powershell
python hochladen.py --einladung "LINK"
```

Danach ohne `--einladung`. Auf beiden Geräten „Rezepte holen“. Zusätzlich ein
Bild knapp unter der Grenze und ein echtes, eigenes Foto:

```powershell
python hochladen.py --kennung re-990002 --bild-kb 1900
```

```powershell
python hochladen.py --kennung re-990003 --bild "FOTO.jpg"
```

## 6. Sperren

„Geräte zeigen“, das andere Gerät sperren. Es verliert spätestens nach zehn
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
| Rechenzeit | 10 ms je Anfrage | misst nur der Betrieb |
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
