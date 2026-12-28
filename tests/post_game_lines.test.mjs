/**
 * Post-game analysis UI tests (run with: node tests/post_game_lines.test.mjs).
 */
import fs from 'node:fs';
import path from 'node:path';
import url from 'node:url';

const __dirname = path.dirname(url.fileURLToPath(import.meta.url));
const html = fs.readFileSync(path.join(__dirname, '..', 'app', 'static', 'index.html'), 'utf8');
const blocks = [...html.matchAll(/<script>\n([\s\S]*?)\n\s*<\/script>/g)].map(match => match[1]);
const mainJs = blocks[1];
const methodMatch = mainJs.match(/    async analyzeFinalPosition\(\) \{([\s\S]*?)\n    \}\n/);
if (!methodMatch) throw new Error('analyzeFinalPosition() not found in app script');
const selectMethodMatch = mainJs.match(/    selectAnalysisLine\(index\) \{([\s\S]*?)\n    \}\n/);
if (!selectMethodMatch) throw new Error('selectAnalysisLine() not found in app script');
const analyzeFinalPosition = new Function(
    `return async function analyzeFinalPosition() {${methodMatch[1]}\n}`
)();
const selectAnalysisLine = new Function(
    `return function selectAnalysisLine(index) {${selectMethodMatch[1]}\n}`
)();

const elements = new Map();
let createdElementId = 0;
function element(id) {
    if (!elements.has(id)) {
        elements.set(id, {
            children: [],
            disabled: false,
            hidden: false,
            textContent: '',
            className: '',
            attributes: {},
            append(...items) { this.children.push(...items); },
            appendChild(item) { this.children.push(item); },
            setAttribute(name, value) { this.attributes[name] = value; },
            replaceChildren() { this.children = []; },
        });
    }
    return elements.get(id);
}

globalThis.document = {
    getElementById: element,
    createElement: () => element(`created-${createdElementId++}`),
};
globalThis.ChessBoard = {
    algebraicToIndex: square => (Number(square[1]) - 1) * 8 + square.charCodeAt(0) - 97,
};

let failures = 0;
function check(condition, message) {
    if (condition) console.log(`  PASS ${message}`);
    else { console.error(`  FAIL ${message}`); failures++; }
}

const app = {
    _analysisRequestId: 0,
    _gameOverShown: false,
    board: {
        getFen: () => 'final-position-fen',
        setAnalysisArrow(from, to) { app.selectedArrow = { from, to }; },
    },
    currentPersonality: 'stockfish',
    selectedArrow: null,
    analyzeFinalPosition,
    selectAnalysisLine,
};
element('btn-analyze-lines').disabled = true;
element('maia-elo-slider').value = '2000';

let fetchCalls = 0;
let requestBody = null;
globalThis.fetch = async (_url, options) => {
    fetchCalls++;
    requestBody = JSON.parse(options.body);
    return {
        ok: true,
        status: 200,
        json: async () => ({
            engine: 'stockfish17',
            lines: [
                { uci: 'e2e4', san: 'e4', line_san: ['e4', 'e5', 'Nf3'], eval_cp: 25 },
                { uci: 'd2d4', san: 'd4', line_san: ['d4', 'd5', 'c4'], eval_cp: 18 },
            ],
        }),
    };
};

await app.analyzeFinalPosition();
check(fetchCalls === 0, 'analysis is unavailable before the game ends');
check(element('btn-analyze-lines').disabled === true, 'pre-game button stays disabled');

app._gameOverShown = true;
element('btn-analyze-lines').disabled = false;
await app.analyzeFinalPosition();
check(fetchCalls === 1, 'requests analysis after game over');
check(requestBody.fen === 'final-position-fen' && requestBody.lines === 3, 'sends the final position and requests three lines');
check(requestBody.elo === 2000, 'uses the selected Stockfish Elo');
check(element('analysis-lines-list').children.length === 2, 'renders returned candidate lines');
check(element('analysis-lines-list').children[0].children[0].children[1].textContent === 'e4 e5 Nf3', 'shows the continuation in SAN');
check(element('analysis-lines-list').children[0].children[0].children[2].textContent === 'White +0.3', 'labels the evaluation as White-perspective pawns');
check(app.selectedArrow.from === 12 && app.selectedArrow.to === 28, 'shows the top candidate move as a board arrow');
element('analysis-lines-list').children[1].children[0].onclick();
check(app.selectedArrow.from === 11 && app.selectedArrow.to === 27, 'selecting another line updates the board arrow');
check(element('analysis-lines-list').children[1].children[0].attributes['aria-pressed'] === 'true',
    'marks the selected line accessibly');

globalThis.fetch = async () => ({ ok: false, status: 404, json: async () => ({}) });
await app.analyzeFinalPosition();
check(element('analysis-lines-status').textContent.includes('static/offline mode'), 'explains when the Python API is unavailable');
check(element('analysis-lines-list').hidden === true, 'hides stale lines when analysis is unavailable');

console.log(failures === 0 ? '\nALL POST-GAME LINE TESTS PASSED' : `\n${failures} TESTS FAILED`);
process.exit(failures === 0 ? 0 : 1);
