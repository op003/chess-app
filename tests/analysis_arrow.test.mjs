/**
 * Post-game analysis arrow rendering tests (run with: node tests/analysis_arrow.test.mjs).
 */
import fs from 'node:fs';
import path from 'node:path';
import url from 'node:url';

const __dirname = path.dirname(url.fileURLToPath(import.meta.url));
const html = fs.readFileSync(path.join(__dirname, '..', 'app', 'static', 'index.html'), 'utf8');
const blocks = [...html.matchAll(/<script>\n([\s\S]*?)\n\s*<\/script>/g)].map(match => match[1]);
const mainJs = blocks[1];

function makeElement(tagName) {
    const attributes = {};
    const children = [];
    let markup = '';
    return {
        tagName,
        attributes,
        children,
        dataset: {},
        style: {},
        className: '',
        classList: { add() {}, remove() {}, contains() { return false; } },
        setAttribute(name, value) { attributes[name] = value; },
        appendChild(child) { children.push(child); },
        get innerHTML() { return markup; },
        set innerHTML(value) { markup = value; children.length = 0; },
    };
}

globalThis.window = globalThis;
globalThis.PIECE_SVGS = new Proxy({}, { get: () => '<svg/>' });
const boardElement = makeElement('div');
globalThis.document = {
    getElementById: () => boardElement,
    createElement: tagName => makeElement(tagName),
    createElementNS: (_namespace, tagName) => makeElement(tagName),
};

const { ChessBoard } = new Function(`${mainJs}\n;return { ChessBoard };`)();
let failures = 0;
function check(condition, message) {
    if (condition) console.log(`  PASS ${message}`);
    else { console.error(`  FAIL ${message}`); failures++; }
}
function arrowLine() {
    const svg = boardElement.children.find(child => child.attributes.class === 'analysis-arrow-layer');
    return svg && svg.children.find(child => child.tagName === 'line');
}

const board = new ChessBoard('board');
board.setAnalysisArrow(ChessBoard.algebraicToIndex('e2'), ChessBoard.algebraicToIndex('e4'));
let line = arrowLine();
check(Boolean(line), 'renders an SVG arrow for a selected candidate');
check(line.attributes.x1 === '4.5' && line.attributes.y1 === '6.5' &&
    line.attributes.x2 === '4.5' && line.attributes.y2 === '4.5',
    'maps algebraic squares to the standard board orientation');

board.flip();
line = arrowLine();
check(line.attributes.x1 === '3.5' && line.attributes.y1 === '1.5' &&
    line.attributes.x2 === '3.5' && line.attributes.y2 === '3.5',
    'keeps the arrow aligned when the board is flipped');

board.setAnalysisArrow(-1, 64);
check(Boolean(arrowLine()), 'ignores out-of-range square indexes without removing the current arrow');
board.clearAnalysisArrow();
check(!arrowLine(), 'removes the arrow when cleared');

console.log(failures === 0 ? '\nALL ANALYSIS ARROW TESTS PASSED' : `\n${failures} TESTS FAILED`);
process.exit(failures === 0 ? 0 : 1);
