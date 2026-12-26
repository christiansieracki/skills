// PROTOTYP, zum Wegwerfen (#92). Der Serverteil: Einladung, Zugang, Einkaufsliste, Rezepte.
// Alles unter /api/ landet hier, der Rest sind Dateien aus public/ und zählt nicht als Anfrage.

const TAG = 24 * 60 * 60 * 1000;
const EINLADUNG_GILT = 7 * TAG;
const ZUGANG_COOKIE_SEKUNDEN = 400 * 24 * 60 * 60; // mehr lassen Browser nicht zu
const BILD_GRENZE = 1_490_000; // D1 erlaubt 2.000.000 Byte für die ganze Zeile, Base64 braucht ein Drittel mehr

class Fehler extends Error {
  constructor(status, text) { super(text); this.status = status; }
}

const hex = (bytes) => [...new Uint8Array(bytes)].map((b) => b.toString(16).padStart(2, "0")).join("");
const geheimnis = () => hex(crypto.getRandomValues(new Uint8Array(32)));
const hash = async (text) => hex(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text)));

// Rechnet mit, wie viele Zeilen D1 für eine Anfrage liest und schreibt: Danach zählt der Tarif.
class Datenbank {
  gelesen = 0;
  geschrieben = 0;
  constructor(d1) { this.d1 = d1; }
  async stapel(...befehle) {
    const ergebnisse = await this.d1.batch(befehle.map(([sql, ...werte]) => this.d1.prepare(sql).bind(...werte)));
    for (const { meta } of ergebnisse) {
      this.gelesen += meta.rows_read ?? 0;
      this.geschrieben += meta.rows_written ?? 0;
    }
    return ergebnisse;
  }
  async zeilen(sql, ...werte) { return (await this.stapel([sql, ...werte]))[0].results; }
}

// Der Zugang kommt als Cookie oder im Kopf `Authorization`. Die App prüft beide Wege einzeln,
// um zu sehen, welcher das Installieren auf den Startbildschirm übersteht.
async function pruefeZugang(anfrage, db) {
  const kopf = anfrage.headers.get("Authorization")?.replace(/^Bearer /, "");
  const cookie = anfrage.headers.get("Cookie")?.match(/(?:^|;\s*)zugang=([0-9a-f]+)/)?.[1];
  const wert = kopf || cookie;
  if (!wert) throw new Fehler(401, "Kein Zugang");
  const [zugang] = await db.zeilen("SELECT nr, person, geraet, gesperrt_am FROM zugang WHERE hash = ?", await hash(wert));
  if (!zugang) throw new Fehler(401, "Zugang unbekannt");
  if (zugang.gesperrt_am) throw new Fehler(403, "Zugang gesperrt");
  return { ...zugang, wert, weg: kopf ? "speicher" : "cookie" };
}

const cookie = (wert) =>
  `zugang=${wert}; Max-Age=${ZUGANG_COOKIE_SEKUNDEN}; Path=/; HttpOnly; Secure; SameSite=Lax`;

async function einloesen(anfrage, db) {
  const { einladung, geraet } = await anfrage.json();
  const einladungsHash = await hash(String(einladung));
  const wert = geheimnis();
  const jetzt = Date.now();
  // Beides in einem Stapel, den D1 ganz oder gar nicht ausführt: Von zwei Geräten gleichzeitig
  // kommt nur eines rein, und keine Einladung verfällt, ohne dass ein Zugang entsteht.
  const [neu] = await db.stapel(
    [`INSERT INTO zugang (hash, person, geraet, angelegt_am)
      SELECT ?, person, ?, ? FROM einladung WHERE hash = ? AND eingeloest_am IS NULL AND gueltig_bis > ?`,
      await hash(wert), String(geraet).slice(0, 80), jetzt, einladungsHash, jetzt],
    ["UPDATE einladung SET eingeloest_am = ? WHERE hash = ? AND eingeloest_am IS NULL AND gueltig_bis > ?",
      jetzt, einladungsHash, jetzt]);
  if (neu.meta.changes === 0) {
    const [zeile] = await db.zeilen("SELECT eingeloest_am FROM einladung WHERE hash = ?", einladungsHash);
    throw new Fehler(410, !zeile ? "Einladung unbekannt" : zeile.eingeloest_am ? "Einladung schon eingelöst" : "Einladung abgelaufen");
  }
  return Response.json({ zugang: wert }, { headers: { "Set-Cookie": cookie(wert) } });
}

async function liste(url, db) {
  const seit = Number(url.searchParams.get("seit") ?? 0);
  const [stand, eintraege] = await db.stapel(
    ["SELECT nr FROM stand"],
    [`SELECT kennung, text, abgehakt, geaendert_am, eintrag.stand, person, geraet
      FROM eintrag JOIN zugang ON zugang.nr = eintrag.zugang WHERE eintrag.stand > ?`, seit]);
  return Response.json({ stand: stand.results[0].nr, eintraege: eintraege.results });
}

// Nimmt Änderungen entgegen, auch lange nach dem Antippen. Je Eintrag gewinnt die spätere
// Änderung; eine doppelt geschickte Änderung zählt einmal.
async function aendern(anfrage, db, zugang) {
  const { jetzt, aenderungen } = await anfrage.json();
  const ankunft = Date.now();
  const versatz = ankunft - jetzt; // gleicht aus, wenn die Uhr des Geräts falsch geht
  const befehle = [["UPDATE stand SET nr = nr + 1"]];
  for (const { kennung, eintrag, text, abgehakt, am } of aenderungen) {
    const wann = Math.min(am + versatz, ankunft);
    befehle.push(
      [`INSERT INTO eintrag (kennung, text, abgehakt, geaendert_am, zugang, stand)
        SELECT ?1, ?2, ?3, ?4, ?5, (SELECT nr FROM stand) WHERE NOT EXISTS (SELECT 1 FROM aenderung WHERE kennung = ?6)
        ON CONFLICT (kennung) DO UPDATE SET
          abgehakt = excluded.abgehakt, geaendert_am = excluded.geaendert_am, zugang = excluded.zugang, stand = excluded.stand
        WHERE excluded.geaendert_am >= eintrag.geaendert_am`,
        eintrag, text, abgehakt ? 1 : 0, wann, zugang.nr, kennung],
      ["INSERT OR IGNORE INTO aenderung VALUES (?, ?, ?, ?, ?, ?)", kennung, eintrag, abgehakt ? 1 : 0, wann, ankunft, zugang.nr]);
  }
  await db.stapel(...befehle);
  // Aus der Datenbank gezählt statt behauptet: So fällt eine verlorene Änderung auf.
  const [{ anzahl }] = await db.zeilen(
    `SELECT COUNT(*) AS anzahl FROM aenderung WHERE kennung IN (${aenderungen.map(() => "?").join(", ")})`,
    ...aenderungen.map((a) => a.kennung));
  return Response.json({ angekommen: anzahl });
}

// Hochladen darf hier jeder Zugang. ADR 0005 verlangt dafür das Recht eines Erfassers, das
// kommt mit der echten App.
async function rezeptHochladen(anfrage, db, kennung) {
  const { titel, inhalt } = await anfrage.json();
  await db.stapel([
    `INSERT INTO rezept VALUES (?, ?, ?)
     ON CONFLICT (kennung) DO UPDATE SET titel = excluded.titel, inhalt = excluded.inhalt`, kennung, titel, inhalt]);
  return Response.json({ kennung });
}

async function bildHochladen(anfrage, db, pfad, rezept) {
  const daten = await anfrage.arrayBuffer();
  if (daten.byteLength > BILD_GRENZE) throw new Fehler(413, `Bild zu groß: ${daten.byteLength} Byte`);
  // Ein Bild je Rezept reicht hier, ein neues ersetzt das alte.
  await db.stapel(["DELETE FROM bild WHERE rezept = ?", rezept], [
    "INSERT INTO bild VALUES (?, ?, ?, ?)",
    pfad, rezept, anfrage.headers.get("Content-Type") ?? "application/octet-stream", new Uint8Array(daten).toBase64()]);
  return Response.json({ pfad, bytes: daten.byteLength });
}

async function beantworte(anfrage, db) {
  const url = new URL(anfrage.url);
  const weg = `${anfrage.method} ${url.pathname.replace("/api", "")}`;
  if (weg === "POST /einloesen") return einloesen(anfrage, db);

  const zugang = await pruefeZugang(anfrage, db);
  const teile = url.pathname.split("/").slice(3).map(decodeURIComponent);
  switch (weg) {
    case "GET /ich":
      // Setzt das Cookie neu, damit es nicht nach 400 Tagen abläuft.
      return Response.json({ nr: zugang.nr, person: zugang.person, geraet: zugang.geraet, weg: zugang.weg },
        { headers: { "Set-Cookie": cookie(zugang.wert) } });
    case "GET /liste": return liste(url, db);
    case "POST /aenderungen": return aendern(anfrage, db, zugang);
    case "POST /einladungen": {
      const einladung = geheimnis();
      await db.stapel(["INSERT INTO einladung VALUES (?, ?, ?, NULL)", await hash(einladung), zugang.person, Date.now() + EINLADUNG_GILT]);
      return Response.json({ einladung });
    }
    case "GET /zugaenge":
      return Response.json(await db.zeilen("SELECT nr, person, geraet, gesperrt_am FROM zugang ORDER BY nr"));
    case "GET /rezepte":
      return Response.json(await db.zeilen(
        "SELECT rezept.kennung, titel, inhalt, pfad AS bild FROM rezept LEFT JOIN bild ON bild.rezept = rezept.kennung ORDER BY rezept.kennung"));
  }
  if (anfrage.method === "POST" && url.pathname.startsWith("/api/sperren/")) {
    await db.stapel(["UPDATE zugang SET gesperrt_am = ? WHERE nr = ?", Date.now(), Number(teile[0])]);
    return Response.json({ gesperrt: Number(teile[0]) });
  }
  if (anfrage.method === "PUT" && url.pathname.startsWith("/api/rezepte/")) return rezeptHochladen(anfrage, db, teile[0]);
  if (url.pathname.startsWith("/api/bilder/")) {
    if (anfrage.method === "PUT") return bildHochladen(anfrage, db, teile[0], url.searchParams.get("rezept"));
    const [bild] = await db.zeilen("SELECT art, daten FROM bild WHERE pfad = ?", teile[0]);
    // Als Text, weil D1 ein BLOB als Liste von Zahlen liefert: Das kostete im Betrieb 10 ms bei
    // 400 KB und 50 ms bei 1,8 MB, und kostenlos gibt es nur 10 ms je Anfrage.
    if (bild) return new Response(Uint8Array.fromBase64(bild.daten), { headers: { "Content-Type": bild.art } });
  }
  throw new Fehler(404, "Gibt es nicht");
}

export default {
  async fetch(anfrage, env) {
    const db = new Datenbank(env.DB);
    let antwort;
    try {
      antwort = await beantworte(anfrage, db);
    } catch (e) {
      if (!(e instanceof Fehler)) console.error(e);
      antwort = Response.json({ fehler: e.message }, { status: e.status ?? 500 });
    }
    antwort.headers.set("X-Zeilen", `${db.gelesen}/${db.geschrieben}`);
    antwort.headers.set("Cache-Control", "no-store");
    return antwort;
  },
};
