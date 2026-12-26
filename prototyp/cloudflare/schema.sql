-- PROTOTYP, zum Wegwerfen (#92). Ein einziger Haushalt, deshalb keine Trennung je Haushalt.
CREATE TABLE IF NOT EXISTS einladung (
  hash TEXT PRIMARY KEY,            -- SHA-256 des Geheimnisses im Link, nie das Geheimnis selbst
  person TEXT NOT NULL,
  gueltig_bis INTEGER NOT NULL,     -- Millisekunden seit 1970
  eingeloest_am INTEGER
);
CREATE TABLE IF NOT EXISTS zugang (
  nr INTEGER PRIMARY KEY,
  hash TEXT NOT NULL UNIQUE,
  person TEXT NOT NULL,
  geraet TEXT NOT NULL,
  angelegt_am INTEGER NOT NULL,
  gesperrt_am INTEGER
);
-- Zählt bei jeder Änderung an der Liste hoch. Die App fragt nur nach Einträgen mit höherem Stand.
CREATE TABLE IF NOT EXISTS stand (eins INTEGER PRIMARY KEY CHECK (eins = 1), nr INTEGER NOT NULL);
INSERT OR IGNORE INTO stand VALUES (1, 0);
CREATE TABLE IF NOT EXISTS eintrag (
  kennung TEXT PRIMARY KEY,
  text TEXT NOT NULL,
  abgehakt INTEGER NOT NULL,
  geaendert_am INTEGER NOT NULL,
  zugang INTEGER NOT NULL,
  stand INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS eintrag_stand ON eintrag (stand);
-- Jede angekommene Änderung, damit sich zählen lässt, ob eine fehlt.
CREATE TABLE IF NOT EXISTS aenderung (
  kennung TEXT PRIMARY KEY,
  eintrag TEXT NOT NULL,
  abgehakt INTEGER NOT NULL,
  geaendert_am INTEGER NOT NULL,
  angekommen_am INTEGER NOT NULL,
  zugang INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS rezept (kennung TEXT PRIMARY KEY, titel TEXT NOT NULL, inhalt TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS bild (pfad TEXT PRIMARY KEY, rezept TEXT NOT NULL, art TEXT NOT NULL, daten TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS bild_rezept ON bild (rezept);
