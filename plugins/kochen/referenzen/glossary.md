# Glossar

Die Fachsprache des Koch-Plugins: Rezepte sammeln, Mahlzeiten planen und
festhalten, was gekocht wurde, für einen ganzen Haushalt.

## Rezepte und ihre Herkunft

**Rezeptsammlung**:
Alle **Rezepte** mit ihrer **Erschließung** und ihren **Quellen**, gemeinsam
für alle **Haushalte**. Gehört keinem Haushalt; jeder liest daraus.
_Avoid_: Datenbank, Bibliothek, Kochbuch

**Rezept**:
Die wortgetreue Abschrift eines Gerichts aus einer **Quelle**, in deren
Sprache, mit deren Mengen und Einheiten. Wird nach dem Import nie verändert;
alles, was dazukommt, steht in der **Erschließung** oder im **Kochprotokoll**.
Ein eigenes Rezept kommt aus dem Kopf eines **Erfassers**: Es gibt wieder, was
er angesagt hat, geordnet und von ihm freigegeben, und steht danach genauso
fest.
_Avoid_: Karte, Rezeptkarte

**Erfasser**:
Eine Person, die mit dem Plugin **Rezepte** in die **Rezeptsammlung**
importiert und **Vormerkungen** abarbeitet. Gehört wie jede Person zu einem
**Haushalt**, erfasst aber für alle. Hat eine **Erfassernummer**, die in der
**Kennung** jedes Rezepts steht, das sie erfasst hat.
_Avoid_: Sammler, Beiträger, Kurator, Pfleger, Importeur

**Erschließung**:
Die Angaben, die Claude beim Import neben das **Rezept** stellt, damit es sich
finden, vorschlagen und einkaufen lässt: Küche, **Gerichtart**, Hauptzutaten,
Aufwand, Schlagworte und eine normalisierte Zutatenliste mit metrischen
Mengen. Ist zweisprachig, Deutsch und Englisch, damit die Suche in beiden
Sprachen über Rezepte beider Sprachen greift. Darf korrigiert werden, der
Rezepttext nicht.
_Avoid_: Metadaten, Tags, Anreicherung

**Gerichtart**:
Was ein **Rezept** auf dem Tisch ist, etwa Hauptgericht, Beilage, Suppe oder
Dessert. Teil der **Erschließung**, aus einer festen Liste im Datenmodell; ein
Rezept kann mehrere haben. Sagt nichts darüber, zu welcher **Mahlzeit** es
geplant wird: Ein Rezept der Gerichtart Frühstück darf auch abends auf den
Tisch.
_Avoid_: Kategorie, Rezeptart, Gang

**Grundrezept**:
Ein **Rezept**, auf das der Text eines anderen verweist, etwa eine
Gewürzmischung, ein Fond oder ein Teig: „Garam Masala, siehe Seite 12“. Ist es
erfasst, nennt die **Erschließung** des anderen seine **Kennung**. Fehlt es,
meldet der Import es als Kandidaten für einen späteren.
_Avoid_: Basisrezept, Unterrezept, Teilrezept

**Quelle**:
Ein Buch, eine Webseite oder ein Dokument, aus dem **Rezepte** stammen, als
eigener Eintrag, damit man es wiederfindet: beim Buch Titel, Autor und wo es
steht, bei einer Webseite die Adresse und eine Sicherungskopie. Jedes Rezept
verweist auf genau eine Quelle und nennt dort die Seite. Nur ein eigenes Rezept
hat keine.
_Avoid_: Herkunft, Referenz

**Vormerkung**:
Ein Hinweis aus der App auf ein Rezept, das noch importiert werden soll, etwa
ein geteilter Link oder ein Foto. Kann aus jedem **Haushalt** kommen und wird
erst durch den Import eines **Erfassers** zum **Rezept**.
_Avoid_: Merkliste, Wunschrezept, Entwurf

## Kochen und Bewerten

**Haushalt**:
Die Menschen, die gemeinsam planen und kochen. Ein Haushalt liest aus der
**Rezeptsammlung** und hat dazu eigene Daten, die andere Haushalte nicht
sehen: **Speiseplan**, **Einkaufsliste**, **Kochprotokoll**, **Grundvorrat**
und welche **Mahlzeiten** es gibt. Eine Person gehört zu genau einem Haushalt.
_Avoid_: Familie, Team, Gruppe

**Speiseplan**:
Der eine fortlaufende Kalender des **Haushalts**, Tag für Tag, mit den
geplanten **Mahlzeiten**. Hat keinen Anfang und kein Ende; planen heißt, die
nächsten Tage zu füllen, ob drei oder sieben.
_Avoid_: Wochenplan, Menüplan, Plan (als eigenes Dokument)

**Mahlzeit**:
Ein Platz an einem Tag im **Speiseplan**, etwa Mittag oder Abend, mit einer
Personenzahl. Trägt ein oder mehrere **Rezepte** oder einen Freitext wie
„Reste von Dienstag“ oder „Pizza bestellen“. Welche Mahlzeiten es gibt, stellt
der Haushalt ein.
_Avoid_: Slot, Gang, Essen

**Einkaufsliste**:
Die gemeinsame Liste des **Haushalts**, zusammengerechnet aus der
normalisierten Zutatenliste der **Rezepte** im **Speiseplan** für einen
gewählten Zeitraum, hochgerechnet auf die Personenzahl, ergänzt um freie
Einträge.
_Avoid_: Einkaufszettel, Shopping-Liste

**Grundvorrat**:
Zutaten, die man immer im Haus hat, etwa Salz, Öl und Gewürze. Die
**Einkaufsliste** blendet sie aus, solange man sie nicht dazuholt.
_Avoid_: Vorrat, Basics, Pantry

**Kochprotokoll**:
Die Liste der Male, die ein **Rezept** tatsächlich gekocht wurde, je Eintrag
mit Datum, Person und optional **Bewertung** und Notiz. Entsteht nur durch
ausdrückliches Abhaken, nie allein durch einen Planeintrag.
_Avoid_: Historie, Verlauf, Logbuch

**Bewertung**:
Ein bis fünf Sterne, die eine Person im **Haushalt** einem **Rezept** im
**Kochprotokoll** gibt. Gilt pro Person; für das Rezept zählt der Schnitt.
_Avoid_: Rating, Note

## Wer in die App kommt

**Einladung**:
Der Link oder QR-Code, mit dem eine Person ihr Gerät in ihren **Haushalt**
bringt. Gilt einmal und nur sieben Tage. Jede Person im Haushalt darf
einladen.
_Avoid_: Freigabelink, Registrierung

**Zugang**:
Was ein Gerät hat, nachdem auf ihm eine **Einladung** eingelöst wurde. Gehört
zu genau einer Person; wer Handy und Tablet nutzt, hat zwei. Lässt sich einzeln
sperren.
_Avoid_: Konto, Login, Anmeldung

**Betreiber**:
Die eine Person, in deren Konto beim Anbieter die App läuft. Legt **Haushalte**
an, lädt deren erste Person ein und hilft, wenn ein Haushalt keinen **Zugang**
mehr hat. Könnte technisch die Daten aller Haushalte einsehen. Ist nicht
dasselbe wie ein **Erfasser**, auch wenn es dieselbe Person sein kann.
_Avoid_: Admin, Administrator

## Wie die Daten abgelegt sind

**Kennung**:
Das unveränderliche Zeichen, an dem ein **Rezept** oder eine **Quelle** zu
erkennen ist, auch wenn sich der Titel oder der Dateiname ändert. Enthält die
**Erfassernummer**, damit zwei **Erfasser** nie dieselbe vergeben, etwa
`re-010001`. Auch die **Mahlzeiten** eines **Haushalts** haben eine, etwa
`abend`; sie gilt nur in diesem Haushalt.
_Avoid_: ID, Rezeptnummer, Schlüssel

**Markerdatei**:
Die Datei, an der das Plugin den Ordner der **Rezeptsammlung** erkennt, gleich
wie er heißt und wo er liegt. Darin stehen die **Erfasser** und die
**Formatversion**.
_Avoid_: Konfigurationsdatei, Einstellungsdatei

**Formatversion**:
Die Zahl in der **Markerdatei**, die sagt, nach welcher Fassung des Datenmodells
die **Rezeptsammlung** geschrieben ist. Ist sie neuer, als das Plugin kennt,
schreibt es nichts und sagt, dass es aktualisiert werden muss. Hat nichts mit
der Version des Plugins zu tun.
_Avoid_: Schemaversion, Datenversion, Version (allein)
