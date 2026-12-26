# Die Rezeptsammlung liegt getrennt von den Daten der Haushalte

Mehrere Haushalte kochen aus denselben Rezepten, planen und kaufen aber jeder
für sich. Deshalb gibt es eine gemeinsame Rezeptsammlung mit Rezepten,
Erschließung und Quellen, und je Haushalt eigene Daten: Speiseplan,
Einkaufsliste, Kochprotokoll, Bewertungen, Mahlzeiten und Grundvorrat. Wer
einen Zugang hat, sieht die Rezeptsammlung und den eigenen Haushalt, sonst
nichts. Dafür sorgt der Serverteil bei jeder Anfrage, nicht die App.

## Considered Options

- **Ein Ordner pro Haushalt mit eigenen Rezepten.** Verworfen: Jeder Haushalt
  müsste dieselben Bücher selbst importieren.
- **Jeder Haushalt hält seine Daten auf seinem eigenen OneDrive.** So war es
  geplant, damit niemand die Daten eines anderen auch nur verwahrt. Entfällt
  mit ADR 0004: Jeder Haushalt bräuchte sonst ein eigenes Konto beim Anbieter.

## Consequences

Was ein Haushalt gekocht und bewertet hat, sieht kein anderer, und Vorschläge
richten sich nur nach dem eigenen Kochprotokoll. Der Betreiber könnte die Daten
technisch einsehen und sagt das den Haushalten vorher. Claude erreicht nur den
Haushalt, zu dem sein Zugang gehört.
