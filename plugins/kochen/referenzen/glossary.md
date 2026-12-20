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
_Avoid_: Karte, Rezeptkarte

**Erfasser**:
Eine Person, die mit dem Plugin **Rezepte** in die **Rezeptsammlung**
importiert und **Vormerkungen** abarbeitet. Gehört wie jede Person zu einem
**Haushalt**, erfasst aber für alle. Hat eine **Erfassernummer**, die in der
Kennung jedes Rezepts steht, das sie erfasst hat.
_Avoid_: Sammler, Beiträger, Kurator, Pfleger, Importeur

**Erschließung**:
Die Angaben, die Claude beim Import neben das **Rezept** stellt, damit es sich
finden, vorschlagen und einkaufen lässt: Küche, Gerichtart, Hauptzutaten,
Aufwand, Schlagworte und eine normalisierte Zutatenliste mit metrischen
Mengen. Ist zweisprachig, Deutsch und Englisch, damit die Suche in beiden
Sprachen über Rezepte beider Sprachen greift. Darf korrigiert werden, der
Rezepttext nicht.
_Avoid_: Metadaten, Tags, Anreicherung

**Quelle**:
Ein Buch, eine Webseite oder ein Dokument, aus dem **Rezepte** stammen, als
eigener Eintrag, damit man es wiederfindet: beim Buch Titel, Autor und wo es
steht, bei einer Webseite die Adresse und eine Sicherungskopie. Jedes Rezept
verweist auf genau eine Quelle und nennt dort die Seite.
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
