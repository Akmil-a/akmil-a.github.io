// Offline support. Bump VERSION whenever you change any file, so phones pick up the update.
const VERSION = 'v10';
const FILES = [
  './',
  'index.html',
  'clozes.json',
  'manifest.webmanifest',
  'fonts/fonts.css',
  'fonts/Inter-400-latin-ext.woff2',
  'fonts/Inter-400-latin.woff2',
  'fonts/Inter-600-latin-ext.woff2',
  'fonts/Inter-600-latin.woff2',
  'fonts/Inter-700-latin-ext.woff2',
  'fonts/Inter-700-latin.woff2',
  'fonts/NotoNaskhArabic-400-arabic.woff2',
  'fonts/NotoNaskhArabic-400-latin-ext.woff2',
  'fonts/NotoNaskhArabic-400-latin.woff2',
  'fonts/NotoNaskhArabic-600-arabic.woff2',
  'fonts/NotoNaskhArabic-600-latin-ext.woff2',
  'fonts/NotoNaskhArabic-600-latin.woff2',
  'fonts/ReemKufi-600-arabic.woff2',
  'fonts/ReemKufi-600-latin-ext.woff2',
  'fonts/ReemKufi-600-latin.woff2',
  'fonts/Fraunces-normal-latin.woff2',
  'fonts/Fraunces-normal-latin-ext.woff2',
  'fonts/Fraunces-italic-latin.woff2',
  'fonts/Fraunces-italic-latin-ext.woff2',
  'icons/icon-192.png',
  'icons/icon-512.png',
  'icons/maskable-512.png',
  'icons/apple-touch-icon.png',
  'icons/favicon-32.png',
];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(VERSION).then(c => c.addAll(FILES)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys()
    .then(keys => Promise.all(keys.filter(k => k !== VERSION).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET' || new URL(req.url).origin !== location.origin) return;
  // sentence audio is streamed by the browser (range requests), so leave it to the normal HTTP cache
  if (new URL(req.url).pathname.includes('/audio/')) return;
  if (req.mode === 'navigate') {
    // the page itself: try the network first so updates show up, fall back to the saved copy offline
    e.respondWith(fetch(req).then(res => {
      const copy = res.clone(); caches.open(VERSION).then(c => c.put('./', copy)); return res;
    }).catch(() => caches.match('./')));
    return;
  }
  // everything else: saved copy first, network if missing
  e.respondWith(caches.match(req).then(hit => hit || fetch(req).then(res => {
    if (res.ok) { const copy = res.clone(); caches.open(VERSION).then(c => c.put(req, copy)) }
    return res;
  })));
});
