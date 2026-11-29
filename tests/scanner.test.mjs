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

console.log(`\n${fail === 0 ? '\uD83C\uDF89 ALL SCANNER TESTS PASSED' : '\u274C FAILURES'} (${pass} passed, ${fail} failed)`);
process.exit(fail === 0 ? 0 : 1);
