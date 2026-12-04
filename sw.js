// Thronn: Seite und Daten immer frisch vom Server holen (keine alte, gespeicherte Version beim Öffnen)
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', e => {
  const r = e.request, p = new URL(r.url).pathname;
  if (r.method === 'GET' && (r.mode === 'navigate' || /\.(html|json|txt)$/.test(p))) {
    e.respondWith(fetch(r, { cache: 'no-store' }).catch(() => fetch(r)));
  }
});
