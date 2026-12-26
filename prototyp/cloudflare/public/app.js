// PROTOTYP, zum Wegwerfen (#92).
"use strict";

const el = (id) => document.getElementById(id);
const FRAGEN_ALLE = 10_000;
const installiert = matchMedia("(display-mode: standalone)").matches || navigator.standalone === true;

// Alles, was dieses Gerät sich merkt. Haken landen erst hier und dann beim Serverteil.
// Browser und installierte App können sich denselben Speicher teilen und zugleich offen sein.
// Deshalb liest jede Änderung ihn frisch: Sonst überschriebe die eine die Haken der anderen.
const lies = () => Object.assign(
  { zugang: null, stand: 0, eintraege: {}, warten: [], getippt: 0, angekommen: 0, anfragen: 0, gelesen: 0, geschrieben: 0, seit: Date.now() },
  JSON.parse(localStorage.getItem("koch-prototyp") ?? "{}"));
let m = lies();
function merke(aendern) {
  m = lies();
  aendern(m);
  localStorage.setItem("koch-prototyp", JSON.stringify(m));
}
addEventListener("storage", () => { m = lies(); zeige(); });

const zustand = { "Geöffnet": installiert ? "als installierte App" : "im Browser" };
document.querySelector(".wo").textContent = installiert ? "in der installierten App" : "im Browser";

function melde(text) {
  el("meldung").textContent = text ?? "";
  el("meldung").hidden = !text;
}

function zeige() {
  zustand["Meine Änderungen"] = `${m.getippt} getippt, ${m.angekommen} beim Server, ${m.warten.length} warten`;
  zustand["Verbraucht"] = `${m.anfragen} Anfragen, ${m.gelesen} Zeilen gelesen, ${m.geschrieben} geschrieben in ${Math.round((Date.now() - m.seit) / 60000)} min`;
  el("zustand").replaceChildren(...Object.entries(zustand).flatMap(([k, v]) => {
    const dt = document.createElement("dt"), dd = document.createElement("dd");
    dt.textContent = k; dd.textContent = v;
    return [dt, dd];
  }));
  const wartend = new Map(m.warten.map((a) => [a.eintrag, a]));
  const eintraege = Object.values(m.eintraege).sort((a, b) => a.text.localeCompare(b.text, "de"));
  for (const e of eintraege) {
    if (!zeilen.has(e.kennung)) zeilen.set(e.kennung, neueZeile(e));
    const { haken, wer } = zeilen.get(e.kennung);
    haken.checked = wartend.has(e.kennung) ? wartend.get(e.kennung).abgehakt : !!e.abgehakt;
    wer.textContent = wartend.has(e.kennung) ? "wartet" : `${e.person}, ${e.geraet}`;
  }
  if (el("liste").children.length !== eintraege.length)
    el("liste").replaceChildren(...eintraege.map((e) => zeilen.get(e.kennung).li));
}

// Eine Zeile bleibt dieselbe, auch wenn neu abgeglichen wird: Würde sie ersetzt, während
// jemand tippt, ginge der Haken schon auf dem Gerät verloren.
const zeilen = new Map();
function neueZeile({ kennung, text }) {
  const li = document.createElement("li"), label = document.createElement("label");
  const haken = document.createElement("input"), name = document.createElement("span"), wer = document.createElement("small");
  haken.type = "checkbox";
  haken.onchange = () => { aendere(kennung, text, haken.checked); abgleich(); };
  name.textContent = text;
  label.append(haken, name, wer);
  li.append(label);
  return { li, haken, wer };
}

async function api(methode, pfad, { json, weg } = {}) {
  const kopf = {};
  if (json) kopf["Content-Type"] = "application/json";
  if (m.zugang && weg !== "cookie") kopf.Authorization = `Bearer ${m.zugang}`;
  const antwort = await fetch(`/api${pfad}`, {
    method: methode, headers: kopf, body: json && JSON.stringify(json),
    credentials: weg === "speicher" ? "omit" : "same-origin",
  });
  const [gelesen, geschrieben] = (antwort.headers.get("X-Zeilen") ?? "0/0").split("/").map(Number);
  merke((m) => { m.anfragen++; m.gelesen += gelesen; m.geschrieben += geschrieben; });
  if (!antwort.ok) {
    const { fehler } = await antwort.json().catch(() => ({ fehler: `HTTP ${antwort.status}` }));
    throw Object.assign(new Error(fehler), { status: antwort.status });
  }
  return antwort;
}

// ---------- Zugang ----------

async function pruefeZugang() {
  const probe = async (weg) => {
    try { return await (await api("GET", "/ich", { weg })).json(); }
    catch (e) { return e; }
  };
  const ueberCookie = await probe("cookie");
  const ueberSpeicher = m.zugang ? await probe("speicher") : new Error("nichts gespeichert");
  const text = (e) => (e instanceof Error ? `nein (${e.message})` : `ja (Zugang ${e.nr}, ${e.person})`);
  zustand["Zugang im Cookie"] = text(ueberCookie);
  zustand["Zugang im Speicher"] = text(ueberSpeicher);
  zustand["Geprüft"] = new Date().toLocaleString("de-DE");
  zustand["Speicher bleibt"] = navigator.storage?.persist ? ((await navigator.storage.persist()) ? "zugesagt" : "nicht zugesagt") : "unbekannt";
  const einer = [ueberSpeicher, ueberCookie].find((e) => !(e instanceof Error));
  const netzfehler = [ueberSpeicher, ueberCookie].some((e) => e instanceof TypeError);
  const drin = !!einer || (netzfehler && Object.keys(m.eintraege).length > 0);
  if (!drin && [ueberSpeicher, ueberCookie].some((e) => e.status === 403)) gesperrt("Zugang gesperrt");
  el("drin").hidden = !drin;
  el("einladen").hidden = drin;
  zeige();
  return drin;
}

function gesperrt(grund) {
  merke((m) => { m.eintraege = {}; m.stand = 0; m.warten = []; });
  el("drin").hidden = true;
  el("einladen").hidden = false;
  el("rezepte").replaceChildren();
  melde(`${grund}. Die Daten auf dem Gerät sind gelöscht.`);
  zeige();
}

el("einloesen").onclick = async () => {
  const einladung = el("link").value.split("einladung=").pop().trim();
  const geraet = (/iPhone|iPad|Android|Windows|Mac/.exec(navigator.userAgent)?.[0] ?? "Gerät") + (installiert ? " (App)" : " (Browser)");
  try {
    const { zugang } = await (await api("POST", "/einloesen", { json: { einladung, geraet } })).json();
    merke((m) => { m.zugang = zugang; m.getippt = m.angekommen = 0; });
    history.replaceState(null, "", "/");
    melde();
    if (await pruefeZugang()) abgleich();
  } catch (e) { melde(e.message); }
};

el("linkkopieren").onclick = () => navigator.clipboard.writeText(el("link").value).then(() => melde("Link kopiert."), (e) => melde(e.message));

el("einladung").onclick = async () => {
  try {
    const { einladung } = await (await api("POST", "/einladungen")).json();
    el("neu").value = `${location.origin}/#einladung=${einladung}`;
    el("neu").hidden = false;
    el("neu").select();
    await navigator.clipboard?.writeText(el("neu").value).then(() => melde("Einladung kopiert."), () => {});
  } catch (e) { melde(e.message); }
};

el("zugaengezeigen").onclick = async () => {
  try {
    const zugaenge = await (await api("GET", "/zugaenge")).json();
    el("zugaenge").replaceChildren(...zugaenge.map((z) => {
      const li = document.createElement("li"), knopf = document.createElement("button");
      li.textContent = `${z.nr}: ${z.person}, ${z.geraet} `;
      knopf.textContent = z.gesperrt_am ? "gesperrt" : "Sperren";
      knopf.disabled = !!z.gesperrt_am;
      knopf.onclick = async () => { await api("POST", `/sperren/${z.nr}`).catch((e) => melde(e.message)); el("zugaengezeigen").click(); };
      li.append(knopf);
      return li;
    }));
  } catch (e) { melde(e.message); }
};

// ---------- Einkaufsliste ----------

function aendere(eintrag, text, abgehakt) {
  merke((m) => {
    m.eintraege[eintrag] ??= { kennung: eintrag, text, abgehakt, person: "", geraet: "", stand: 0 };
    m.warten.push({ kennung: crypto.randomUUID(), eintrag, text, abgehakt, am: Date.now() });
    m.getippt++;
  });
  zeige();
}

let laeuft = false;
async function abgleich() {
  if (laeuft || el("drin").hidden) return;
  laeuft = true;
  try {
    while (m.warten.length) {
      const teil = m.warten.slice(0, 20);
      const { angekommen } = await (await api("POST", "/aenderungen", { json: { jetzt: Date.now(), aenderungen: teil } })).json();
      if (angekommen !== teil.length) throw new Error(`nur ${angekommen} von ${teil.length} Änderungen angekommen`);
      const geschickt = new Set(teil.map((a) => a.kennung));
      merke((m) => {
        const uebrig = m.warten.filter((a) => !geschickt.has(a.kennung));
        m.angekommen += m.warten.length - uebrig.length;
        m.warten = uebrig;
        // Bis der Stand vom Server da ist, zeigt die Liste den eigenen Haken.
        for (const a of teil) if (m.eintraege[a.eintrag]) m.eintraege[a.eintrag].abgehakt = a.abgehakt;
      });
    }
    const { stand, eintraege } = await (await api("GET", `/liste?seit=${m.stand}`)).json();
    merke((m) => {
      for (const e of eintraege) if (e.stand >= (m.eintraege[e.kennung]?.stand ?? 0)) m.eintraege[e.kennung] = e;
      m.stand = Math.max(m.stand, stand);
    });
    zustand["Zuletzt abgeglichen"] = new Date().toLocaleTimeString("de-DE");
    melde();
  } catch (e) {
    if (e.status === 401 || e.status === 403) gesperrt(e.message);
    else melde(`Kein Abgleich: ${e.message}. Haken warten auf diesem Gerät.`);
  } finally {
    laeuft = false;
    zeige();
  }
}

el("fuellen").onclick = () => {
  const satz = Date.now().toString(36).slice(-4);
  for (const ware of ["Butter", "Eier", "Ingwer", "Joghurt", "Kokosmilch", "Linsen", "Mehl", "Milch", "Reis", "Zwiebeln"])
    aendere(crypto.randomUUID(), `${ware} ${satz}`, false);
  abgleich();
};

// Gefragt wird nur, solange die Liste zu sehen ist: sonst kostet sie Anfragen für nichts.
setInterval(() => { if (document.visibilityState === "visible") abgleich(); }, FRAGEN_ALLE);
document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible") abgleich(); });
addEventListener("online", abgleich);

// ---------- Rezepte ----------

el("holen").onclick = async () => {
  try {
    const rezepte = await (await api("GET", "/rezepte")).json();
    const kaesten = [];
    for (const r of rezepte) {
      const kasten = document.createElement("article"), titel = document.createElement("h3"), text = document.createElement("p");
      titel.textContent = r.titel;
      text.textContent = r.inhalt;
      text.style.whiteSpace = "pre-line";
      kasten.append(titel, text);
      if (r.bild) {
        const start = performance.now();
        const bild = document.createElement("img"), angabe = document.createElement("small");
        // Über fetch statt über src, damit auch der Zugang aus dem Speicher gilt.
        try {
          const daten = await (await api("GET", `/bilder/${encodeURIComponent(r.bild)}`)).blob();
          bild.src = URL.createObjectURL(daten);
          bild.alt = r.titel;
          angabe.textContent = `${r.bild}: ${Math.round(daten.size / 1000)} KB in ${Math.round(performance.now() - start)} ms`;
        } catch (e) { angabe.textContent = `${r.bild}: ${e.message}`; }
        kasten.append(bild, angabe);
      }
      kaesten.push(kasten);
    }
    el("rezepte").replaceChildren(...kaesten);
    zeige();
  } catch (e) { melde(e.message); }
};

// ---------- Start ----------

el("kopieren").onclick = () => navigator.clipboard.writeText(
  Object.entries(zustand).map(([k, v]) => `${k}: ${v}`).join("\n")).then(() => melde("Kopiert."), (e) => melde(e.message));

navigator.serviceWorker?.register("sw.js").catch((e) => melde(`Ohne Netz startet die App nicht: ${e.message}`));
if (location.hash.startsWith("#einladung=")) el("link").value = location.href;
pruefeZugang().then((drin) => { if (drin) abgleich(); });
