// Service worker: full offline reading after the first visit.
const CACHE = 'aj-v10';
const PRECACHE = [
    "",
    "index.html",
    "css/app.css",
    "js/site.js",
    "manifest.webmanifest",
    "favicon.png",
    "icon-192.png",
    "icon-512.png",
    "icon-maskable-512.png",
    "apple-touch-icon.png",
    "fonts/amiri-arabic.woff2",
    "data/adhkar.json",
    "data/tasbih.json",
    "data/hadith.json",
    "data/quran-index.json",
    "data/quran/001.json",
    "data/quran/002.json",
    "data/quran/003.json",
    "data/quran/004.json",
    "data/quran/005.json",
    "data/quran/006.json",
    "data/quran/007.json",
    "data/quran/008.json",
    "data/quran/009.json",
    "data/quran/010.json",
    "data/quran/011.json",
    "data/quran/012.json",
    "data/quran/013.json",
    "data/quran/014.json",
    "data/quran/015.json",
    "data/quran/016.json",
    "data/quran/017.json",
    "data/quran/018.json",
    "data/quran/019.json",
    "data/quran/020.json",
    "data/quran/021.json",
    "data/quran/022.json",
    "data/quran/023.json",
    "data/quran/024.json",
    "data/quran/025.json",
    "data/quran/026.json",
    "data/quran/027.json",
    "data/quran/028.json",
    "data/quran/029.json",
    "data/quran/030.json",
    "data/quran/031.json",
    "data/quran/032.json",
    "data/quran/033.json",
    "data/quran/034.json",
    "data/quran/035.json",
    "data/quran/036.json",
    "data/quran/037.json",
    "data/quran/038.json",
    "data/quran/039.json",
    "data/quran/040.json",
    "data/quran/041.json",
    "data/quran/042.json",
    "data/quran/043.json",
    "data/quran/044.json",
    "data/quran/045.json",
    "data/quran/046.json",
    "data/quran/047.json",
    "data/quran/048.json",
    "data/quran/049.json",
    "data/quran/050.json",
    "data/quran/051.json",
    "data/quran/052.json",
    "data/quran/053.json",
    "data/quran/054.json",
    "data/quran/055.json",
    "data/quran/056.json",
    "data/quran/057.json",
    "data/quran/058.json",
    "data/quran/059.json",
    "data/quran/060.json",
    "data/quran/061.json",
    "data/quran/062.json",
    "data/quran/063.json",
    "data/quran/064.json",
    "data/quran/065.json",
    "data/quran/066.json",
    "data/quran/067.json",
    "data/quran/068.json",
    "data/quran/069.json",
    "data/quran/070.json",
    "data/quran/071.json",
    "data/quran/072.json",
    "data/quran/073.json",
    "data/quran/074.json",
    "data/quran/075.json",
    "data/quran/076.json",
    "data/quran/077.json",
    "data/quran/078.json",
    "data/quran/079.json",
    "data/quran/080.json",
    "data/quran/081.json",
    "data/quran/082.json",
    "data/quran/083.json",
    "data/quran/084.json",
    "data/quran/085.json",
    "data/quran/086.json",
    "data/quran/087.json",
    "data/quran/088.json",
    "data/quran/089.json",
    "data/quran/090.json",
    "data/quran/091.json",
    "data/quran/092.json",
    "data/quran/093.json",
    "data/quran/094.json",
    "data/quran/095.json",
    "data/quran/096.json",
    "data/quran/097.json",
    "data/quran/098.json",
    "data/quran/099.json",
    "data/quran/100.json",
    "data/quran/101.json",
    "data/quran/102.json",
    "data/quran/103.json",
    "data/quran/104.json",
    "data/quran/105.json",
    "data/quran/106.json",
    "data/quran/107.json",
    "data/quran/108.json",
    "data/quran/109.json",
    "data/quran/110.json",
    "data/quran/111.json",
    "data/quran/112.json",
    "data/quran/113.json",
    "data/quran/114.json",
    "data/search-quran.json",
    "data/seerah.json",
    "data/prophets/index.json",
    "data/source-quran.json"
];

self.addEventListener('install', (e) => {
    e.waitUntil((async () => {
        const c = await caches.open(CACHE);
        // One failure must not abort the whole install.
        await Promise.allSettled(PRECACHE.map(async (u) => {
            try {
                const r = await fetch(new Request(u, { cache: 'reload' }));
                if (r && r.ok) await c.put(u, r);
            } catch (err) { /* offline asset: cached later on demand */ }
        }));
        await self.skipWaiting();
    })());
});

self.addEventListener('activate', (e) => {
    e.waitUntil((async () => {
        const keys = await caches.keys();
        await Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k)));
        await self.clients.claim();
    })());
});

async function networkFirst(req, fallbackUrl) {
    const c = await caches.open(CACHE);
    try {
        // Revalidate with the server so a deploy shows up at once instead of
        // waiting out GitHub Pages' ten minute cache window.
        const r = await fetch(new Request(req, { cache: 'no-cache' }));
        if (r && r.ok) c.put(req, r.clone());
        return r;
    } catch (err) {
        const hit = await c.match(req);
        if (hit) return hit;
        if (fallbackUrl) {
            const fb = await c.match(fallbackUrl);
            if (fb) return fb;
        }
        throw err;
    }
}

async function cacheFirst(req) {
    const c = await caches.open(CACHE);
    const hit = await c.match(req);
    if (hit) return hit;
    const r = await fetch(req);
    if (r && r.ok) c.put(req, r.clone());
    return r;
}

self.addEventListener('fetch', (e) => {
    const req = e.request;
    if (req.method !== 'GET') return;
    const url = new URL(req.url);
    if (url.origin !== self.location.origin) return;

    if (req.mode === 'navigate') {
        e.respondWith(networkFirst(req, 'index.html'));
        return;
    }
    // Hashed framework files and data never change for a given URL.
    // Tafsir audio is fetched the first time a surah is opened and kept after
    // that, so a surah she has listened to stays available offline.
    // The Quran text never changes for a given URL, so it stays cache-first.
    if (url.pathname.includes('/data/quran/')) {
        e.respondWith(cacheFirst(req));
        return;
    }
    // Everything else under /data/ is content that gets updated (prophets,
    // tafsir manifest, hadith), so revalidate and fall back to the cache.
    if (url.pathname.includes('/data/')) {
        e.respondWith(networkFirst(req));
        return;
    }
    if (url.pathname.includes('/_framework/') ||
        url.pathname.includes('/audio/') || /\.(woff2|png|ogg)$/.test(url.pathname)) {
        e.respondWith(cacheFirst(req));
        return;
    }
    e.respondWith(networkFirst(req));
});
