// v1.12: Live Scanner pure-logic tests (buildFen / isValidFen)
import fs from 'node:fs';
import path from 'node:path';
import url from 'node:url';

const __dirname = path.dirname(url.fileURLToPath(import.meta.url));
globalThis.window = globalThis;   // scanner.js targets the browser; provide a stub

let pass = 0, fail = 0;
function check(cond, msg) {
    if (cond) { pass++; console.log('  \u2705 ' + msg); }
    else { fail++; console.log('  \u274C ' + msg); }
}

const src = fs.readFileSync(path.join(__dirname, '..', 'app', 'static', 'js', 'scanner.js'), 'utf8');
new Function(src + '\n;return window;')();
const T = globalThis.ScannerTest;
check(typeof T === 'object' && T !== null, 'window.ScannerTest exists');
check(typeof globalThis.LiveScanner === 'object', 'window.LiveScanner exists');

// buildFen
const startGrid = [
    ['r', 'n', 'b', 'q', 'k', 'b', 'n', 'r'],
    ['p', 'p', 'p', 'p', 'p', 'p', 'p', 'p'],
    ['.', '.', '.', '.', '.', '.', '.', '.'],
    ['.', '.', '.', '.', '.', '.', '.', '.'],
    ['.', '.', '.', '.', '.', '.', '.', '.'],
    ['.', '.', '.', '.', '.', '.', '.', '.'],
    ['P', 'P', 'P', 'P', 'P', 'P', 'P', 'P'],
    ['R', 'N', 'B', 'Q', 'K', 'B', 'N', 'R'],
];
const fen = T.buildFen(startGrid, 'w');
check(fen === 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w - - 0 1', `buildFen startpos correct (got: ${fen})`);
check(T.isValidFen(fen), 'isValidFen accepts startpos');

// empty board -> invalid (no kings)
const empty = Array.from({ length: 8 }, () => ['.', '.', '.', '.', '.', '.', '.', '.']);
check(!T.isValidFen(T.buildFen(empty, 'w')), 'isValidFen rejects king-less board');

// two white kings -> invalid
const twoK = empty.map(r => r.slice());
twoK[0][4] = 'k'; twoK[4][4] = 'K'; twoK[7][3] = 'K';
check(!T.isValidFen(T.buildFen(twoK, 'w')), 'isValidFen rejects double kings');

// nine pawns -> invalid
const nineP = empty.map(r => r.slice());
nineP[0][4] = 'k'; nineP[7][4] = 'K';
for (let i = 0; i < 9 && i < 8; i++) nineP[1][i] = 'P';
nineP[3][0] = 'P';
check(!T.isValidFen(T.buildFen(nineP, 'w')), 'isValidFen rejects 9 pawns');

// width validation: row length must equal 8
check(!T.isValidFen('ppppppppp/8/8/8/8/8/PPPPPPPP/RNBQKBNR w - - 0 1'), 'isValidFen rejects 9-wide rank');
check(!T.isValidFen('rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP w - - 0 1'), 'isValidFen rejects 7 ranks');

// midgame sample (h7 pawn missing, black to move)
const mid = 'r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R';
check(T.isValidFen(mid + ' b - - 0 1'), 'isValidFen accepts midgame position');

// PIECE_CHARS coverage
check(Object.keys(T.PIECE_CHARS).length === 12, '12 piece glyphs mapped');
check(T.TYPES.length === 12, '12 template types');

// v1.14.1 regression guards: the silent-scanner bug (functions called but never defined)
check(/\bfunction useMedia\s*\(/.test(src), 'useMedia is DEFINED (was called-but-missing bug)');
check(/\bfunction startFromImage\s*\(/.test(src), 'startFromImage is DEFINED (mobile fallback)');
check(src.includes('* S.mediaW / r.width'), 'bindTeach uses S.mediaW/S.mediaH (no undefined `video` reference)');

// fenDiag counting
const diagGrid = [
    ['r', '.', 'b', 'q', 'k', 'b', '.', 'r'],
    ['.', '.', '.', '.', '.', '.', '.', '.'],
    ['.', '.', 'n', '.', '.', '.', '.', '.'],
    ['.', '.', '.', '.', '.', '.', '.', '.'],
    ['.', '.', '.', '.', 'P', '.', '.', '.'],
    ['.', '.', '.', '.', '.', 'N', '.', '.'],
    ['P', '.', '.', '.', '.', '.', 'P', '.'],
    ['R', '.', 'B', 'Q', 'K', '.', 'N', 'R'],
];
const d1 = T.fenDiag(diagGrid);
check(d1.pieces === 17 && d1.wk === 1 && d1.bk === 1, `fenDiag counts pieces/kings (got ${JSON.stringify(d1)})`);
const d2 = T.fenDiag(empty);
check(d2.pieces === 0 && d2.wk === 0 && d2.bk === 0, 'fenDiag zero on empty grid');

// invalidMsg guidance ladder
const m0 = T.invalidMsg({ pieces: 0, wk: 0, bk: 0 }, 1, 0);
check(m0.includes('0/32') && m0.includes('ลากกรอบใหม่'), 'invalidMsg: empty read → drag-frame guidance');
const mNoKing = T.invalidMsg({ pieces: 20, wk: 1, bk: 0 }, 1, 0.3);
check(mNoKing.includes('พระครบสองฝั่ง'), 'invalidMsg: missing king → full-board guidance');
const mSkin = T.invalidMsg({ pieces: 24, wk: 1, bk: 1 }, 2, 0.18);
check(mSkin.includes('Teach Mode') && mSkin.includes('chess.com'), 'invalidMsg: skin mismatch → Teach Mode guidance');
const mWait = T.invalidMsg({ pieces: 30, wk: 1, bk: 1 }, 1, 0.4);
check(mWait.includes('ปรับความเสถียร'), 'invalidMsg: transient → keep-waiting message');

console.log(`\n${fail === 0 ? '\uD83C\uDF89 ALL SCANNER TESTS PASSED' : '\u274C FAILURES'} (${pass} passed, ${fail} failed)`);
process.exit(fail === 0 ? 0 : 1);
