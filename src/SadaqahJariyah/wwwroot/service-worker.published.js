// Offline support: precaches the app shell, keeps every content file the reader
// opens, and serves index.html for client-side routes.
const CACHE = 'sadaqah-jariyah-v1';
const DATA_CACHE = 'sadaqah-jariyah-data-v1';

self.addEventListener('install', event => {
    event.waitUntil((async () => {
        const cache = await caches.open(CACHE);
        await cache.addAll(self.assetsManifest.assets.map(a => a.url));
        self.skipWaiting();
    })());
});

self.addEventListener('activate', event => {
    event.waitUntil((async () => {
        const keys = await caches.keys();
        await Promise.all(keys.filter(k => k !== CACHE && k !== DATA_CACHE).map(k => caches.delete(k)));
        self.clients.claim();
    })());
});

async function dataFirst(request) {
    const cache = await caches.open(DATA_CACHE);
    const hit = await cache.match(request);
    if (hit) return hit;
    const res = await fetch(request);
    if (res && res.ok) cache.put(request, res.clone());
    return res;
}

self.addEventListener('fetch', event => {
    const req = event.request;
    if (req.method !== 'GET') return;

    const url = new URL(req.url);
    if (url.origin !== self.location.origin) return; // recitation audio stays online

    if (url.pathname.includes('/data/')) {
        event.respondWith(dataFirst(req));
        return;
    }

    if (req.mode === 'navigate') {
        event.respondWith((async () => {
            try {
                return await fetch(req);
            } catch {
                const cache = await caches.open(CACHE);
                return (await cache.match('index.html')) || Response.error();
            }
        })());
        return;
    }

    event.respondWith((async () => {
        const cache = await caches.open(CACHE);
        const hit = await cache.match(req);
        if (hit) return hit;
        try {
            const res = await fetch(req);
            if (res && res.ok && res.type === 'basic') cache.put(req, res.clone());
            return res;
        } catch {
            return hit || Response.error();
        }
    })());
});
