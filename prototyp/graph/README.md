# Prototyp: Zugriff über Graph

Zum Wegwerfen (#92). Eine Seite im Browser, die so mit Microsoft Graph
spricht, wie es die Koch-App ohne eigenen Server tun müsste, und Zeile für
Zeile protokolliert, was geht. Die Fragen stehen in `docs/offene-punkte.md`
unter „Koch-Plugin: Was der Prototyp klären muss“. Der Code wird nicht
weiterverwendet, was bleibt, sind die Antworten als Kommentar an #85. Ist
#92 erledigt, wird dieser Ordner gelöscht.

Client-ID und Freigabelinks werden auf der Seite eingegeben und bleiben im
Browser. In diesem Ordner stehen keine.

## 1. Registrierung

Wie in `docs/kochen/entra-registrierung.md`, mit der Umleitungs-URI
`http://localhost:8765/`.

## 2. Testdaten auf deinem OneDrive

Eine Test-Rezeptsammlung und ein Test-Haushalt, damit die echten Daten
unberührt bleiben:

```powershell
python plugins/kochen/scripts/anlegen.py rezeptsammlung --wurzel "$env:OneDrive\Kochen-Prototyp\Rezeptsammlung"
python plugins/kochen/scripts/anlegen.py haushalt --wurzel "$env:OneDrive\Kochen-Prototyp\Haushalt" --name Prototyp --person Test
```

Ein oder zwei Dateien nach `rezepte\` legen, damit es etwas zu lesen gibt.

Dann auf onedrive.live.com teilen, jeweils für die zweite Person
(„Bestimmte Personen“, ihre Mailadresse):

| Ordner | Recht | Link ins Feld |
|---|---|---|
| `Rezeptsammlung` | Anzeigen | Freigabelink der Rezeptsammlung |
| `Rezeptsammlung\vormerkungen` | Bearbeiten | Freigabelink von `vormerkungen` |
| `Haushalt` | Bearbeiten | Freigabelink des Haushalts |

## 3. Seite starten

```powershell
python -m http.server 8765 --bind 127.0.0.1 --directory prototyp/graph
```

Dann `http://localhost:8765/` öffnen, genau so, nicht über `127.0.0.1`, sonst
passt die Umleitungs-URI nicht. Client-ID und die drei Links eintragen,
speichern.

## 4. Durchlauf mit der zweiten Person

Am einfachsten auf deinem Rechner in einem InPrivate-Fenster: Die zweite
Person meldet sich dort mit ihrem eigenen Microsoft-Konto an und stimmt zu.
Dann „Alle der Reihe nach“. Die Prüfungen:

1. Anmeldung mit privatem Konto, erteilte Rechte.
2. Rezeptsammlung über ihren Freigabelink auflösen, erst ohne, dann mit
   Einlösen des Links; Ordner listen; `rezeptsammlung.json` lesen, einmal
   über die `downloadUrl` und einmal direkt über `/content`.
3. Eine Datei in `vormerkungen\` schreiben, über den Link der Sammlung und
   über den eigenen Link von `vormerkungen\`. Daneben direkt in die Sammlung
   schreiben, was verweigert werden muss.
4. Haushalt auf deinem OneDrive lesen und schreiben, mit Prüfung der Version:
   Überschreiben mit aktuellem eTag geht, mit veraltetem kommt 412; Anlegen
   unter vorhandenem Namen mit `conflictBehavior=fail` kommt 409.
5. Ob die Sammlung als Verknüpfung in „Meine Dateien“ steht (für Punkt 5).

Zum Vergleich einmal mit deinem eigenen Konto durchlaufen lassen: Dann meldet
die Seite, dass alles auf dem eigenen OneDrive liegt.

Zum Schluss „Testdateien löschen“, dann das Protokoll durchsehen und kopieren.

## 5. Synchronisieren bei einem anderen Erfasser

Das prüft keine Seite, das geht nur am Rechner der zweiten Person mit dem
OneDrive-Programm von Windows. Für Erfasser teilst du die Test-Sammlung mit
**Bearbeiten**, nicht nur zum Lesen.

1. Die zweite Person öffnet auf onedrive.live.com unter „Geteilt“ die
   Sammlung und wählt „Zu ‚Meine Dateien‘ hinzufügen“.
2. Erscheint der Ordner im Explorer unter OneDrive, mit allen Dateien?
   Prüfung 5 der Seite meldet jetzt „eingetragen“.
3. Du legst eine Datei an, sie legt eine an: Kommen beide beim anderen an,
   und wie schnell?
4. Beide ändern dieselbe Datei kurz nacheinander: Was macht OneDrive daraus?
5. Findet das Plugin die Sammlung dort:
   `python plugins/kochen/scripts/pruefen.py --wurzel "<Pfad im Explorer>"`.
6. Nach einem Neustart des Rechners: Ist der Ordner noch da und synchron?

## 6. Ergebnisse

Protokoll und Beobachtungen zum Synchronisieren als Kommentar an #85. Hält
die Architektur, ein ADR unter `docs/adr/kochen/`; sonst #85 auf den
Ausweichweg mit gehosteter Datenbank nachziehen. Dann den Punkt
„Koch-Plugin: Was der Prototyp klären muss“ aus `docs/offene-punkte.md`
nehmen und diesen Ordner löschen.
