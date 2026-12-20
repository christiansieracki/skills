# Das Rezept bleibt wortgetreu, alles Weitere steht in der Erschließung

Ein Rezept ist die wortgetreue Abschrift aus seiner Quelle, in deren Sprache
und mit deren Einheiten, und wird nach dem Import nie verändert. So lässt sich
jedes Rezept mit dem Buch oder der Seite vergleichen, aus der es kommt. Damit
es sich trotzdem suchen, vorschlagen, umrechnen und einkaufen lässt, legt
Claude beim Import eine getrennte Erschließung an: zweisprachige Schlagworte,
Küche, Gerichtart, Hauptzutaten und eine normalisierte Zutatenliste mit
metrischen Mengen. Die Erschließung darf korrigiert werden, der Rezepttext
nicht.

## Considered Options

- **Rezepte beim Import ins Deutsche übersetzen und auf metrische Einheiten
  umschreiben**, wie es eine einheitliche Sammlung nahelegt. Verworfen: Der
  Haushalt kocht aus deutschen und englischen Büchern und will den Text so
  lesen, wie er im Buch steht.
- **Rezepte wortgetreu lassen und ohne Erschließung durchsuchen.** Verworfen:
  „Lust auf Curry“ fände dann nur Rezepte, in denen das Wort steht, und eine
  Einkaufsliste aus „2 cups flour“ und „250 g Mehl“ ließe sich nicht
  zusammenrechnen.

## Consequences

Portionen umrechnen kann die App nur über die normalisierte Zutatenliste. Beim
Kochen für mehr Personen zeigt sie den Originaltext und daneben die
umgerechnete Liste.
