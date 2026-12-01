/**
 * Theme system test (run with: node tests/theme.test.mjs)
 * v1.14: board themes, piece sets, UI light/dark mode — all switchable mid-game.
 */
import fs from 'node:fs';
import path from 'node:path';
import url from 'node:url';

const __dirname = path.dirname(url.fileURLToPath(import.meta.url));
const html = fs.readFileSync(path.join(__dirname, '..', 'app', 'static', 'index.html'), 'utf8');

let pass = 0, fail = 0;
function check(name, cond) {
    if (cond) { pass++; console.log('  PASS', name); }
    else { fail++; console.log('  FAIL', name); }
}

// ---------- 1) markup: nav button + modal + grids ----------
for (const id of ['btn-open-theme', 'theme-modal', 'btn-close-theme', 'board-theme-grid', 'piece-set-grid', 'ui-mode-dark', 'ui-mode-light']) {
    check(`markup #${id}`, html.includes(`id="${id}"`));
}

// ---------- 2) CSS: 8 board themes + light mode + swatch styles ----------
const boardIds = ['green', 'blue', 'wood', 'marble', 'purple', 'coral', 'ice', 'night'];
for (const b of boardIds) check(`css data-board=${b}`, html.includes(`body[data-board="${b}"]`));
check('css light mode overrides', html.includes('body[data-ui="light"]'));
check('css theme-grid', html.includes('.theme-grid'));
check('css theme-swatch.active ring', html.includes('.theme-swatch.active'));

// ---------- 3) persistence keys ----------
check('ls board key', html.includes("'chess_theme_board'"));
check('ls pieces key', html.includes("'chess_theme_pieces'"));
check('ls ui key', html.includes("'chess_theme_ui'"));

// ---------- 4) every inline script block compiles ----------
const blocks = [...html.matchAll(/<script>\n([\s\S]*?)\n\s*<\/script>/g)].map(m => m[1]);
check('script blocks >= 3', blocks.length >= 3);
blocks.forEach((src, i) => {
    try { new Function(src); check(`script block ${i} compiles`, true); }
    catch (e) { check(`script block ${i} compiles (${e.message})`, false); }
});

// ---------- 5) piece set engine — functional ----------
const main = blocks[1];
const mStart = main.indexOf('// === v1.14 THEME ENGINE START ===');
const mEnd = main.indexOf('// === v1.14 THEME ENGINE END ===');
check('engine markers present', mStart !== -1 && mEnd !== -1 && mEnd > mStart);
if (mStart !== -1 && mEnd !== -1) {
    const code = main.slice(mStart, mEnd);
    const fakeWhite = `<svg style="fill:#ffffff; stroke:#222;"></svg>`;
    const fakeBlack = `<svg style="fill:#2b2b2b; stroke:#e0e0e0;"></svg><path style="fill:#fff;"/>`;
    const keys = ['P', 'N', 'B', 'R', 'Q', 'K', 'p', 'n', 'b', 'r', 'q', 'k'];
    const PIECE_SVGS = {};
    for (const k of keys) PIECE_SVGS[k] = k === k.toUpperCase() ? fakeWhite : fakeBlack;

    const api = new Function('PIECE_SVGS', code + '\nreturn { PIECE_SETS, PIECE_SET_LABELS, applyPieceSet };')(PIECE_SVGS);
    check('4 piece sets (classic/neo/gold/neon)', Object.keys(api.PIECE_SETS).join(',') === 'classic,neo,gold,neon');
    check('12 keys per set', Object.values(api.PIECE_SETS).every(s => Object.keys(s).length === 12));
    check('neo white recolored', api.PIECE_SETS.neo.P.includes('#f9f9f9') && !api.PIECE_SETS.neo.P.includes('#ffffff'));
    check('neo black recolored', api.PIECE_SETS.neo.p.includes('#35302c') && !api.PIECE_SETS.neo.p.includes('#2b2b2b'));
    check('gold white recolored', api.PIECE_SETS.gold.K.includes('#f2cf7e'));
    check('neon black recolored', api.PIECE_SETS.neon.k.includes('#1e1b4b'));
    check('classic == pristine templates', api.PIECE_SETS.classic.P.includes('#ffffff'));
    check('labels are Thai', api.PIECE_SET_LABELS.neo === 'โมเดิร์น' && api.PIECE_SET_LABELS.classic === 'คลาสสิก');

    api.applyPieceSet('gold');
    check('apply gold mutates PIECE_SVGS in place', PIECE_SVGS.P.includes('#f2cf7e') && PIECE_SVGS.p.includes('#3a2d16'));
    check('apply gold persists choice', code.includes("localStorage.setItem('chess_theme_pieces'"));
    api.applyPieceSet('classic');
    check('apply classic restores original colors', PIECE_SVGS.P.includes('#ffffff') && !PIECE_SVGS.P.includes('#f2cf7e'));
    api.applyPieceSet('unknown-set');
    check('unknown set falls back to classic', PIECE_SVGS.P.includes('#ffffff'));
}

// ---------- 6) wiring: instant mid-game switch hooks ----------
const lastBlock = blocks[blocks.length - 1];
check('wiring re-renders board', lastBlock.includes('window.app.board.render()'));
check('wiring refreshes captured bars', lastBlock.includes('window.app.renderCaptured()'));
check('wiring sets data-board on body', lastBlock.includes("setAttribute('data-board'"));
check('wiring sets data-ui on body', lastBlock.includes("setAttribute('data-ui'"));
check('wiring boots saved board theme', lastBlock.includes("lsGet(LS.board)"));

console.log(`\n${pass} passed, ${fail} failed`);
process.exit(fail ? 1 : 0);
