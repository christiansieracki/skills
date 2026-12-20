# Entra-Registrierung der Koch-App

Die Koch-App meldet Personen mit ihrem privaten Microsoft-Konto an und liest
und schreibt über Microsoft Graph, ohne eigenen Server (#85, #92). Dafür
braucht sie eine Registrierung in Microsoft Entra. Hier steht, wie sie
angelegt wird. Kennungen, Links und Kontonamen stehen hier nicht (ADR 0002
unter `docs/adr/kochen/`): Die Client-ID kommt später in das App-Repo, nicht
in dieses.

## Tenant

Mit einem privaten Microsoft-Konto allein lässt sich in der Regel keine App
mehr registrieren: Das Portal meldet, Registrierungen außerhalb eines
Verzeichnisses seien abgekündigt. Die Registrierung braucht ein Verzeichnis
(Tenant). App-Registrierungen gehören zu Entra ID Free und kosten nichts.
Bezahlte Angebote wie Entra ID P1/P2, Visual-Studio- oder
Entwickler-Abonnements braucht es nicht.

Wege zu einem Tenant, Stand Dezember 2026, nicht alle belegt:

1. Mit dem privaten Konto direkt im Entra Admin Center versuchen. Klappt
   meist nicht, kostet aber nur einen Versuch.
2. Ein kostenloses Azure-Konto, der von Microsoft beschriebene Weg. Es legt
   ein „Standardverzeichnis“ an. Das kostenlose Abo wird nach 30 Tagen
   abgeschaltet, wenn es nicht auf nutzungsbasierte Abrechnung umgestellt
   wird. Der Tenant bleibt dann bestehen. Ob sich die Registrierung danach
   noch ändern lässt, ist nicht belegt. Nutzungsbasiert ohne Ressourcen
   kostet nichts; mit einer Budgetwarnung absichern.
3. „Kostenlos testen“ auf der Preisseite von Microsoft Entra soll einen
   Tenant ohne Azure-Abo anlegen. Nicht belegt.

Ein Tenant, den Microsoft für inaktiv hält, kann gesperrt und später
gelöscht werden. Daran hinge die ganze App, das gehört zu den Ergebnissen des
Prototyps.

Welcher Weg genommen wurde und was er verlangt hat, gehört hierher, sobald
die Registrierung steht.

## Registrierung

Im Microsoft Entra Admin Center unter Anwendungen › App-Registrierungen ›
Neue Registrierung:

| Feld | Wert |
|---|---|
| Name | Koch-App |
| Unterstützte Kontotypen | Nur private Microsoft-Konten |
| Umleitungs-URI, Plattform | Single-Page-Anwendung (SPA) |
| Umleitungs-URI, Adresse | `http://localhost:8765/` für den Prototyp, später die Adresse der App auf GitHub Pages dazu |

Danach unter API-Berechtigungen › Berechtigung hinzufügen › Microsoft Graph ›
Delegierte Berechtigungen:

- `User.Read` (ist schon eingetragen)
- `Files.ReadWrite.All`: nötig, weil die App an Ordner auf fremden OneDrives
  kommt, die geteilt wurden. `Files.ReadWrite` reicht nur für die eigenen
  Dateien.

Eine Administratorzustimmung braucht es bei privaten Konten nicht. Jede
Person stimmt bei ihrer ersten Anmeldung selbst zu.

Kein geheimer Schlüssel, kein Zertifikat: Eine App im Browser kann keines
geheim halten, die Anmeldung läuft über PKCE.

Die App meldet über `https://login.microsoftonline.com/consumers` an. Die
Client-ID steht in der Übersicht der Registrierung als
„Anwendungs-ID (Client)“.

Meldet die Anmeldung einen Fehler zur Version der Zugriffstoken, im Manifest
`requestedAccessTokenVersion` auf `2` setzen.
