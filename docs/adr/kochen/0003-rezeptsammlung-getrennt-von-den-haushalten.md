# Die Rezeptsammlung liegt getrennt von den Daten der Haushalte

Mehrere Haushalte kochen aus denselben Rezepten, planen und kaufen aber jeder
für sich. Deshalb gibt es zwei Arten von Datenorten: eine gemeinsame
Rezeptsammlung mit Rezepten, Erschließung und Quellen, und je Haushalt einen
eigenen Ort für Speiseplan, Einkaufsliste, Kochprotokoll, Bewertungen,
Mahlzeiten und Grundvorrat. Jeder Haushalt legt seine Daten auf sein eigenes
OneDrive und teilt sie nur unter sich. Die App kennt genau zwei Orte: die
Rezeptsammlung und den eigenen Haushalt.

## Considered Options

- **Ein Ordner pro Haushalt mit eigenen Rezepten.** Verworfen: Jeder Haushalt
  müsste dieselben Bücher selbst importieren.
- **Alles in einem Ordner, Haushalte als Unterordner.** Verworfen: Dann läge
  jeder Speiseplan auf dem OneDrive eines anderen, und jeder Haushalt könnte
  die Daten der anderen lesen.

## Consequences

Was ein Haushalt gekocht und bewertet hat, sieht kein anderer, und Vorschläge
richten sich nur nach dem eigenen Kochprotokoll. Ein Skill, der den Speiseplan
füllt, erreicht nur Haushalte, deren Daten auf dem Rechner synchronisiert sind,
auf dem er läuft.
