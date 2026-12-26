// PROTOTYP, zum Wegwerfen (#92). Alles, was der Betreiber am Rechner tut.
// Adresse und Datenbank-Nummer landen in .lokal/ und wrangler.jsonc, beide stehen in .gitignore.
import { spawnSync } from "node:child_process";
import { createHash, randomBytes } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, writeFileSync, rmSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import qrcode from "qrcode";

const HIER = dirname(fileURLToPath(import.meta.url));
const LOKAL = join(HIER, ".lokal");
const KONFIG = join(HIER, "wrangler.jsonc");
const ADRESSE = join(LOKAL, "adresse.txt");
const NAME = "koch-prototyp";
export const LOKALE_ADRESSE = "http://localhost:8787";
mkdirSync(LOKAL, { recursive: true });

export function wrangler(args, { still = false, umgebung = {} } = {}) {
  const lauf = spawnSync(process.execPath, [join(HIER, "node_modules/wrangler/bin/wrangler.js"), ...args], {
    cwd: HIER, encoding: "utf8", stdio: still ? "pipe" : "inherit",
    env: { ...process.env, WRANGLER_HIDE_BANNER: "true", WRANGLER_SEND_METRICS: "false", ...umgebung },
  });
  if (lauf.status !== 0) {
    if (still) console.error(lauf.stdout, lauf.stderr);
    throw new Error(`wrangler ${args.slice(0, 2).join(" ")} ist gescheitert`);
  }
  return lauf.stdout;
}

function schreibeKonfig(datenbankNummer) {
  writeFileSync(KONFIG, JSON.stringify({
    name: NAME,
    main: "worker.js",
    compatibility_date: "2026-12-01",
    workers_dev: true,
    preview_urls: false,
    assets: { directory: "public", run_worker_first: ["/api/*"] },
    d1_databases: [{ binding: "DB", database_name: NAME, database_id: datenbankNummer }],
    observability: { enabled: true },
  }, null, 2));
}

export const datenbank = (ort, sql) => wrangler(["d1", "execute", NAME, ort, "--yes", "--json", "--command", sql], { still: true });
export const schema = (ort) => wrangler(["d1", "execute", NAME, ort, "--yes", "--file", "schema.sql"], { still: true });

// Ein Aufruf von wrangler dauert Sekunden, deshalb mehrere Einladungen auf einmal.
export function lade(ort, ...personen) {
  const neu = personen.map(({ person, tage = 7 }) => {
    const geheimnis = randomBytes(32).toString("hex");
    const hash = createHash("sha256").update(geheimnis).digest("hex");
    const gueltigBis = Date.now() + tage * 24 * 60 * 60 * 1000;
    return { geheimnis, zeile: `('${hash}', '${person.replaceAll("'", "''")}', ${gueltigBis}, NULL)` };
  });
  datenbank(ort, `INSERT INTO einladung VALUES ${neu.map((n) => n.zeile).join(", ")}`);
  return neu.map((n) => n.geheimnis);
}

export const lokaleKonfig = () => { if (!existsSync(KONFIG)) schreibeKonfig("lokal"); };

const befehle = {
  einrichten() {
    let liste = JSON.parse(wrangler(["d1", "list", "--json"], { still: true }));
    if (!liste.some((d) => d.name === NAME)) {
      wrangler(["d1", "create", NAME, "--location", "weur", "--update-config=false"], { still: true });
      liste = JSON.parse(wrangler(["d1", "list", "--json"], { still: true }));
    }
    schreibeKonfig(liste.find((d) => d.name === NAME).uuid);
    schema("--remote");
    console.log("Datenbank steht. Weiter mit: node werkzeug.mjs ausliefern");
  },
  ausliefern() {
    const ausgabe = join(LOKAL, "ausliefern.ndjson");
    rmSync(ausgabe, { force: true });
    wrangler(["deploy"], { umgebung: { WRANGLER_OUTPUT_FILE_PATH: ausgabe } });
    const zeilen = readFileSync(ausgabe, "utf8").trim().split("\n").map((z) => JSON.parse(z));
    const adresse = zeilen.flatMap((z) => z.targets ?? []).find((t) => t.includes("workers.dev"));
    if (!adresse) throw new Error("Keine Adresse unter workers.dev gefunden, siehe Ausgabe oben");
    writeFileSync(ADRESSE, adresse.startsWith("http") ? adresse : `https://${adresse}`);
    console.log("Weiter mit: node werkzeug.mjs einladen <Name>");
  },
  async einladen(person = "Test") {
    if (!existsSync(ADRESSE)) throw new Error("Erst: node werkzeug.mjs ausliefern");
    // Hinter dem #, damit das Geheimnis nie in einer Anfrage oder einem Protokoll steht.
    const link = `${readFileSync(ADRESSE, "utf8").trim()}/#einladung=${lade("--remote", { person })[0]}`;
    console.log(await qrcode.toString(link, { type: "terminal", small: true }));
    console.log(`Einladung für ${person}, gilt einmal und sieben Tage:\n${link}`);
  },
  messen() {
    // Zeilen und Größe der Datenbank. Anfragen und Rechenzeit stehen im Dashboard beim Worker.
    wrangler(["d1", "info", NAME]);
    console.log(JSON.parse(datenbank("--remote",
      "SELECT (SELECT COUNT(*) FROM aenderung) AS aenderungen, (SELECT COUNT(*) FROM bild) AS bilder, (SELECT SUM(LENGTH(daten)) FROM bild) AS bytes_bilder"))[0].results);
  },
  lokal() {
    lokaleKonfig();
    schema("--local");
    console.log(`Einladung: ${LOKALE_ADRESSE}/#einladung=${lade("--local", { person: "Test" })[0]}`);
    wrangler(["dev", "--port", "8787"]);
  },
};

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const [befehl, ...rest] = process.argv.slice(2);
  if (!befehle[befehl]) {
    console.error(`Befehle: ${Object.keys(befehle).join(", ")}`);
    process.exit(2);
  }
  try {
    await befehle[befehl](...rest);
  } catch (e) {
    console.error(e.message);
    process.exit(1);
  }
}
