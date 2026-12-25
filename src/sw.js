// Offline mode: try the fresh version first, open the saved one when there is no network.
const CACHE = "task-map-__VERSION__";
const FILES = ["./", "manifest.webmanifest", "icons/icon-192.png", "icons/icon-512.png", "icons/apple-touch-icon.png"];
self.addEventListener("install", e => e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES)).then(() => self.skipWaiting())));
self.addEventListener("activate", e => e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith("task-map-") && k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim())));
self.addEventListener("fetch", e => {
  if (e.request.method !== "GET" || new URL(e.request.url).origin !== location.origin) return;
  if (e.request.mode === "navigate") {
    const fresh = fetch(e.request).then(r => { if (r.ok) { const copy = r.clone(); caches.open(CACHE).then(c => c.put("./", copy)); } return r; });
    const slow = new Promise(res => setTimeout(res, 3500)).then(() => caches.match("./"));
    e.respondWith(Promise.race([fresh, slow.then(r => r || fresh)]).catch(() => caches.match("./")));
  } else e.respondWith(caches.match(e.request).then(r => r || fetch(e.request)));
});
