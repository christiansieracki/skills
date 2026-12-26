// PROTOTYP, zum Wegwerfen (#92). Spielt zwei Geräte und das Skript durch.
//   node durchlauf.mjs           gegen eine Datenbank auf diesem Rechner
//   node durchlauf.mjs --remote  gegen den Serverteil bei Cloudflare
import { spawn, spawnSync } from "node:child_process";
import { mkdirSync, readFileSync } from "node:fs";
import { LOKALE_ADRESSE, datenbank, neueEinladungen, lokaleKonfig, schema } from "./werkzeug.mjs";

const fern = process.argv.includes("--remote");
const ort = fern ? "--remote" : "--local";
const basis = fern ? readFileSync(".lokal/adresse.txt", "utf8").trim() : LOKALE_ADRESSE;
let fehler = 0;
const pruefe = (ok, text) => { console.log(`${ok ? "✓" : "✗"} ${text}`); if (!ok) fehler++; };

async function ruf(methode, pfad, { zugang, keks, json } = {}) {
  const kopf = { ...(zugang && { Authorization: `Bearer ${zugang}` }), ...(keks && { Cookie: `zugang=${keks}` }) };
  const start = performance.now();
  const antwort = await fetch(`${basis}/api${pfad}`, { method: methode, headers: kopf, body: json && JSON.stringify(json) });
  const daten = await antwort.arrayBuffer();
  const text = () => JSON.parse(new TextDecoder().decode(daten));
  return { status: antwort.status, bytes: daten.byteLength, ms: Math.round(performance.now() - start), zeilen: antwort.headers.get("X-Zeilen"), text };
}
const loese = (geheimnis, geraet) => ruf("POST", "/einloesen", { json: { einladung: geheimnis, geraet } });

let server;
if (!fern) {
  lokaleKonfig();
  schema(ort);
}
const einladungen = neueEinladungen(ort, { person: "Durchlauf A" }, { person: "Durchlauf B" }, { person: "Durchlauf Skript" }, { person: "Zu spät", tage: -1 });
try {
  if (!fern) {
    server = spawn(process.execPath, ["node_modules/wrangler/bin/wrangler.js", "dev", "--port", "8787", "--show-interactive-dev-session=false"], { stdio: "ignore" });
    for (let i = 0; i < 60 && !(await fetch(basis).catch(() => null)); i++) await new Promise((r) => setTimeout(r, 500));
  }

  for (const pfad of ["/ich", "/liste", "/rezepte", "/bilder/re-990001.png"])
    pruefe((await ruf("GET", pfad)).status === 401, `ohne Zugang gibt ${pfad} nichts heraus`);

  const beide = await Promise.all([loese(einladungen[0], "Gerät A"), loese(einladungen[0], "Fremdes Gerät")]);
  pruefe(beide.map((a) => a.status).sort().join() === "200,410", "dieselbe Einladung gleichzeitig auf zwei Geräten: nur eines kommt rein");
  pruefe((await loese(einladungen[0], "Noch einmal")).status === 410, "eine eingelöste Einladung gilt nicht noch einmal");
  pruefe((await loese(einladungen[3], "Zu spät")).status === 410, "eine abgelaufene Einladung gilt nicht");
  const a = beide.find((x) => x.status === 200).text().zugang;
  const b = (await loese(einladungen[1], "Gerät B")).text().zugang;
  pruefe((await ruf("GET", "/ich", { zugang: a })).text().weg === "speicher", "Zugang im Kopf der Anfrage gilt");
  pruefe((await ruf("GET", "/ich", { keks: a })).text().weg === "cookie", "Zugang im Cookie gilt");

  // Zwei Geräte haken je 50 verschiedene Einträge ab, B hat sie vor einer halben Stunde ohne Netz getippt.
  const neu = (eintrag, abgehakt, am) => ({ kennung: crypto.randomUUID(), eintrag, text: `Durchlauf ${eintrag.slice(0, 4)}`, abgehakt, am });
  const jetzt = Date.now(), halbeStunde = 30 * 60 * 1000;
  const eintraege = Array.from({ length: 100 }, () => crypto.randomUUID());
  const schicke = (zugang, aenderungen, uhr = Date.now()) => ruf("POST", "/aenderungen", { zugang, json: { jetzt: uhr, aenderungen } });
  const teile = (liste) => Array.from({ length: Math.ceil(liste.length / 10) }, (_, i) => liste.slice(i * 10, i * 10 + 10));
  for (const teil of teile(eintraege)) await schicke(a, teil.map((e) => neu(e, false, jetzt - 2 * halbeStunde)));
  const vonA = eintraege.slice(0, 50).map((e) => neu(e, true, Date.now()));
  const vonB = eintraege.slice(50).map((e) => neu(e, true, jetzt - halbeStunde));
  await Promise.all([...teile(vonA).map((t) => schicke(a, t)), ...teile(vonB).map((t) => schicke(b, t))]);
  const stand = async (zugang) => new Map((await ruf("GET", "/liste?seit=0", { zugang })).text().eintraege.map((e) => [e.kennung, e]));
  for (const [name, zugang] of [["A", a], ["B", b]]) {
    const liste = await stand(zugang);
    const da = eintraege.filter((e) => liste.get(e)?.abgehakt).length;
    pruefe(da === 100, `Gerät ${name} sieht ${da} von 100 gleichzeitig gesetzten Haken`);
  }

  const [streit, falscheUhr] = [crypto.randomUUID(), crypto.randomUUID()];
  await schicke(a, [neu(streit, true, Date.now() - 60_000)]);
  const spaeter = neu(streit, false, Date.now() - halbeStunde);
  await schicke(b, [spaeter]);
  pruefe((await stand(a)).get(streit).abgehakt === 1, "derselbe Eintrag: die spätere Änderung gewinnt, auch wenn die frühere später ankommt");
  const nochmal = await schicke(b, [spaeter]);
  pruefe(nochmal.text().angekommen === 1, "eine doppelt geschickte Änderung zählt einmal");
  await schicke(a, [neu(falscheUhr, false, Date.now() - 60_000)]);
  await schicke(b, [neu(falscheUhr, true, Date.now() - 5 * halbeStunde)], Date.now() - 5 * halbeStunde); // Uhr geht 2,5 Stunden nach
  pruefe((await stand(a)).get(falscheUhr).abgehakt === 1, "ein Gerät mit falscher Uhr verliert seinen Haken nicht");

  const aktuell = (await ruf("GET", "/liste?seit=0", { zugang: a })).text().stand;
  const leer = await ruf("GET", `/liste?seit=${aktuell}`, { zugang: a });
  console.log(`· eine Nachfrage ohne Neues: ${leer.zeilen} Zeilen gelesen/geschrieben, ${leer.bytes} Byte`);

  // Das Skript mit eigenem Benutzerordner, damit ein echter Zugang unberührt bleibt.
  const heim = `${process.cwd()}/.lokal/heim`;
  mkdirSync(heim, { recursive: true });
  const skript = (...args) => spawnSync("python", ["hochladen.py", ...args], { encoding: "utf8", env: { ...process.env, USERPROFILE: heim, HOME: heim, PYTHONUTF8: "1" } });
  for (const [kennung, kb, ...rest] of [["re-990001", "400", "--einladung", `${basis}/#einladung=${einladungen[2]}`], ["re-990002", "1500"]]) {
    const lauf = skript("--kennung", kennung, "--bild-kb", kb, ...rest);
    if (lauf.status !== 0) console.log(lauf.stdout, lauf.stderr);
    const bild = await ruf("GET", `/bilder/${kennung}.png`, { zugang: b });
    pruefe(lauf.status === 0 && bild.status === 200 && bild.bytes > kb * 900, `Skript lädt hoch, Gerät B holt das Bild: ${Math.round(bild.bytes / 1000)} KB in ${bild.ms} ms`);
  }

  const zugaenge = (await ruf("GET", "/zugaenge", { zugang: a })).text();
  for (const person of ["Durchlauf B", "Durchlauf Skript"])
    for (const z of zugaenge.filter((z) => z.person === person && !z.gesperrt_am)) await ruf("POST", `/sperren/${z.nr}`, { zugang: a });
  for (const pfad of ["/ich", "/liste", "/rezepte", "/bilder/re-990001.png"])
    pruefe((await ruf("GET", pfad, { zugang: b })).status === 403, `mit gesperrtem Zugang gibt ${pfad} nichts heraus`);
  const abgelehnt = skript();
  pruefe(abgelehnt.status !== 0 && abgelehnt.stderr.includes("HTTP 403") && abgelehnt.stderr.includes("Zugang gesperrt"), "mit gesperrtem Zugang lädt das Skript nichts hoch");
  pruefe((await ruf("GET", "/ich", { zugang: a })).status === 200, "der andere Zugang gilt weiter");
} finally {
  server?.kill();
  // Damit die Liste für den Versuch mit den Handys leer ist.
  datenbank(ort, `DELETE FROM aenderung WHERE eintrag IN (SELECT kennung FROM eintrag WHERE text LIKE 'Durchlauf %');
    DELETE FROM eintrag WHERE text LIKE 'Durchlauf %'; DELETE FROM bild; DELETE FROM rezept`);
}
console.log(fehler ? `${fehler} Prüfungen gescheitert` : "Alles bestanden");
process.exit(fehler ? 1 : 0);
