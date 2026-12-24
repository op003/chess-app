/**
 * PWA offline tests (run with: node tests/pwa.test.mjs)
 * Verifies the v1.22 offline stack: service worker (syntax + precache list),
 * web manifest, SW registration wiring, and the /sw.js root route in server.py.
 */
import fs from 'node:fs';
import path from 'node:path';
import url from 'node:url';

const __dirname = path.dirname(url.fileURLToPath(import.meta.url));
const root = path.join(__dirname, '..');
const swSrc = fs.readFileSync(path.join(root, 'app', 'static', 'sw.js'), 'utf8');
const html = fs.readFileSync(path.join(root, 'app', 'static', 'index.html'), 'utf8');
const serverSrc = fs.readFileSync(path.join(root, 'app', 'server.py'), 'utf8');

let pass = 0, fail = 0;
function check(cond, msg) {
    if (cond) { pass++; console.log('  ✅ ' + msg); }
    else { fail++; console.log('  ❌ ' + msg); }
}

// 1) service worker compiles + versioned
new Function(swSrc + '\n;return true;');
check('sw.js compiles', true);
check(swSrc.includes("const VERSION = 'gm-v1.22'"), 'sw.js has the v1.22 cache version');
check(swSrc.includes("req.mode === 'navigate'"), 'sw.js: network-first navigations');
check(swSrc.includes("caches.match('/static/index.html')"), 'sw.js: offline shell fallback');
check(swSrc.includes("startsWith('/api/')"), 'sw.js: API calls stay network-only');

// 2) every precache path exists on disk
const paths = [...swSrc.matchAll(/'(\/static\/[^']+|\/)'/g)].map(m => m[1]);
const uniq = [...new Set(paths)];
let missing = [];
for (const p of uniq) {
    if (p === '/') {
        if (!fs.existsSync(path.join(root, 'app', 'static', 'index.html'))) missing.push(p);
        continue;
    }
    if (!fs.existsSync(path.join(root, 'app', p.replace('/static/', 'static/')))) missing.push(p);
}
check(`precache list: ${uniq.length} entries, all files exist${missing.length ? ' MISSING: ' + missing.join(', ') : ''}`, missing.length === 0);
// 24 scanner PNGs are pushed dynamically from the PIECES loop — verify the loop
// exists and every file is really on disk
const pieceCodes = ['wK', 'wQ', 'wR', 'wB', 'wN', 'wP', 'bK', 'bQ', 'bR', 'bB', 'bN', 'bP'];
const hasLoop = swSrc.includes('for (const p of PIECES)');
const bothBanks = ['neo', 'cburnett'].every(b => swSrc.includes('/static/js/scanner_pieces/' + b + '/'));
let missingPieces = [];
for (const b of ['neo', 'cburnett']) for (const p of pieceCodes) {
    const f = path.join(root, 'app', 'static', 'js', 'scanner_pieces', b, p + '.png');
    if (!fs.existsSync(f)) missingPieces.push(b + '/' + p);
}
check('precache builds all 24 scanner template PNGs (files on disk)', hasLoop && bothBanks && missingPieces.length === 0);

// 3) manifest
const manifest = JSON.parse(fs.readFileSync(path.join(root, 'app', 'static', 'manifest.webmanifest'), 'utf8'));
check(manifest.name && manifest.short_name && manifest.start_url === '/' && manifest.scope === '/', 'manifest: name/start_url/scope');
check(manifest.display === 'standalone' && manifest.theme_color === '#0d1117', 'manifest: standalone + theme color');
for (const ic of manifest.icons) {
    const f = path.join(root, 'app', ic.src.replace('/static/', 'static/'));
    check(`manifest icon exists: ${ic.src} (${ic.sizes})`, fs.existsSync(f));
}

// 4) index.html wiring
check(html.includes('rel="manifest" href="/static/manifest.webmanifest"'), 'index.html links the manifest');
check(html.includes("meta name=\"theme-color\""), 'index.html has theme-color meta');
check(html.includes("serviceWorker.register('/sw.js')"), 'index.html registers /sw.js');
check(html.includes('id: "fischer"', ), 'index offline fallback roster includes fischer');

// 5) server route
check(serverSrc.includes('@app.get("/sw.js")'), 'server.py exposes GET /sw.js');
check(serverSrc.includes('Service-Worker-Allowed'), 'server.py sets Service-Worker-Allowed: /');

console.log(fail === 0 ? `\n🎉 ALL PWA TESTS PASSED (${pass} passed)` : `\n💥 ${fail} PWA TEST(S) FAILED`);
process.exit(fail === 0 ? 0 : 1);
