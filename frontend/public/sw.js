// Keeps the app shell, and with it the emergency numbers, working with no signal.
// Never stores /api responses: they are health data.
// shortcut: files from old releases stay cached, change this name if the cache ever gets large
const CACHE = 'hd-shell-1'

self.addEventListener('install', (e) => {
  e.waitUntil(
    (async () => {
      const cache = await caches.open(CACHE)
      const page = await fetch('/', { cache: 'no-store' })
      const html = await page.clone().text()
      // A Set, because addAll fails completely if one file is listed twice.
      await cache.addAll([...new Set([...html.matchAll(/(?:src|href)="(\/[^"]+)"/g)].map((m) => m[1]))])
      await cache.put('/', page)
      self.skipWaiting()
    })(),
  )
})
self.addEventListener('activate', (e) =>
  e.waitUntil(
    (async () => {
      for (const name of await caches.keys()) if (name !== CACHE) await caches.delete(name)
      await self.clients.claim()
    })(),
  ),
)

self.addEventListener('fetch', (e) => {
  const url = new URL(e.request.url)
  if (e.request.method !== 'GET' || url.origin !== location.origin || url.pathname.startsWith('/api/')) return
  e.respondWith(
    (async () => {
      const cache = await caches.open(CACHE)
      // Hashed files never change, so the saved copy is always right.
      const saved = await cache.match(e.request)
      if (saved && url.pathname.startsWith('/assets/')) return saved
      try {
        const fresh = await fetch(e.request)
        if (fresh.ok) cache.put(e.request.mode === 'navigate' ? '/' : e.request, fresh.clone())
        return fresh
      } catch (err) {
        const fallback = saved || (e.request.mode === 'navigate' && (await cache.match('/')))
        if (fallback) return fallback
        throw err
      }
    })(),
  )
})
