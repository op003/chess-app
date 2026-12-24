/* Gambit Master service worker (v1.22) — full offline play.
 *
 * Strategy:
 *  - Navigations: network-first (so version updates arrive when online),
 *    falling back to the cached app shell when the network is unreachable.
 *  - Same-origin static assets: cache-first (they are versioned by the app).
 *  - /api/* and /ws: network only — the page's own offline JS engine
 *    (window.offlineEngine) covers bot moves when the server is unreachable.
 */
const VERSION = 'gm-v1.22';
const SHELL_CACHE = VERSION + '-shell';
const ASSET_CACHE = VERSION + '-assets';

const SHELL = [
    '/',
    '/static/index.html',
    '/static/manifest.webmanifest',
    '/static/js/app.js',
    '/static/js/board.js',
    '/static/js/gambits.js',
    '/static/js/offline_engine.js',
    '/static/js/pieces.js',
    '/static/js/review.js',
    '/static/js/sounds.js',
    '/static/js/training.js',
    '/static/js/scanner.js',
    '/static/avatars/fischer.png',
    '/static/avatars/tal.png',
    '/static/icons/icon-192.png',
    '/static/icons/icon-512.png',
];

const PIECES = ['wK', 'wQ', 'wR', 'wB', 'wN', 'wP', 'bK', 'bQ', 'bR', 'bB', 'bN', 'bP'];
for (const p of PIECES) {
    SHELL.push('/static/js/scanner_pieces/neo/' + p + '.png');
    SHELL.push('/static/js/scanner_pieces/cburnett/' + p + '.png');
}

self.addEventListener('install', (event) => {
    event.waitUntil(
        caches.open(SHELL_CACHE)
            .then((cache) => cache.addAll(SHELL))
            .then(() => self.skipWaiting())
    );
});

self.addEventListener('activate', (event) => {
    event.waitUntil(
        caches.keys().then((keys) =>
            Promise.all(keys.filter((k) => !k.startsWith(VERSION)).map((k) => caches.delete(k)))
        ).then(() => self.clients.claim())
    );
});

self.addEventListener('fetch', (event) => {
    const req = event.request;
    if (req.method !== 'GET') return;
    const url = new URL(req.url);
    if (url.origin !== self.location.origin) return;
    if (url.pathname.startsWith('/api/') || url.pathname.startsWith('/ws')) return; // network only

    // Page loads: network first, cached app shell offline.
    if (req.mode === 'navigate') {
        event.respondWith(
            fetch(req).then((res) => {
                const copy = res.clone();
                caches.open(SHELL_CACHE).then((c) => c.put('/static/index.html', copy));
                return res;
            }).catch(() => caches.match('/static/index.html'))
        );
        return;
    }

    // Static assets: cache first.
    event.respondWith(
        caches.match(req).then((hit) => {
            if (hit) return hit;
            return fetch(req).then((res) => {
                if (res.ok) {
                    const copy = res.clone();
                    caches.open(ASSET_CACHE).then((c) => c.put(req, copy));
                }
                return res;
            }).catch(() => caches.match('/static/index.html'));
        })
    );
});
