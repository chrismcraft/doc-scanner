// Doc Scanner service worker: app shell precached, big libraries cached on first use.
const VERSION = "v1";
const SHELL = `shell-${VERSION}`;
const LIBS = "libs-v1"; // vendor files have versioned names, so this cache rarely needs to change
const SHELL_FILES = ["./", "index.html", "manifest.webmanifest", "icon-180.png", "icon-192.png", "icon-512.png"];
const PRECACHE_LIBS = [
  "vendor/pdf-lib-1.17.1.min.js",
  "vendor/opencv-4.10.0.js",
  "vendor/tesseract/tesseract.min.js",
  "vendor/tesseract/worker.min.js",
  "vendor/tesseract/lang/eng.traineddata.gz",
];

self.addEventListener("install", (e) => {
  e.waitUntil((async () => {
    await (await caches.open(SHELL)).addAll(SHELL_FILES);
    const libs = await caches.open(LIBS);
    for (const f of PRECACHE_LIBS) {
      if (!(await libs.match(f))) { try { await libs.add(f); } catch (_) { /* fetched again on first use */ } }
    }
    self.skipWaiting();
  })());
});

self.addEventListener("activate", (e) => {
  e.waitUntil((async () => {
    for (const k of await caches.keys()) if (k !== SHELL && k !== LIBS) await caches.delete(k);
    await self.clients.claim();
  })());
});

self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin) return;
  if (url.pathname.includes("/vendor/")) {
    // Cache first: these never change under the same name.
    e.respondWith((async () => {
      const cache = await caches.open(LIBS);
      const hit = await cache.match(e.request, { ignoreSearch: true });
      if (hit) return hit;
      const res = await fetch(e.request);
      if (res.ok) cache.put(e.request, res.clone());
      return res;
    })());
    return;
  }
  // App shell: network first so updates arrive, cache when offline.
  e.respondWith((async () => {
    try {
      const res = await fetch(e.request);
      if (res.ok) (await caches.open(SHELL)).put(e.request, res.clone());
      return res;
    } catch (_) {
      return (await caches.match(e.request, { ignoreSearch: true })) || (await caches.match("index.html"));
    }
  })());
});
