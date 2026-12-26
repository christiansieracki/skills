// PROTOTYP, zum Wegwerfen (#92). Hält nur die Seite selbst vor, nie Antworten aus /api/.
const ZWISCHENSPEICHER = "koch-prototyp-1";
const DATEIEN = ["/", "/app.js", "/manifest.webmanifest", "/symbol.png"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(ZWISCHENSPEICHER).then((c) => c.addAll(DATEIEN)));
  self.skipWaiting();
});
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));
self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin || url.pathname.startsWith("/api/")) return;
  // Erst das Netz, damit ein neuer Stand der Seite sofort ankommt, und der wird vorgehalten.
  e.respondWith((async () => {
    try {
      const antwort = await fetch(e.request);
      if (antwort.ok) await (await caches.open(ZWISCHENSPEICHER)).put(url.pathname, antwort.clone());
      return antwort;
    } catch {
      return (await caches.match(url.pathname)) ?? caches.match("/");
    }
  })());
});
