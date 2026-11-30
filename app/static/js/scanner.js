/**
 * Live Board Scanner (v1.12) — real-time screen scan → FEN → Stockfish analysis.
 *
 * Pipeline: getDisplayMedia → user drags a frame over the board → 64-square
 * template matching (default bank = rendered Unicode glyphs; Teach Mode crops
 * patches from the user's real screen for their exact piece skin) → FEN
 * (validated) → /api/bot/move (Stockfish 17, elo 2850) → eval bar + ARROW
 * overlay showing the recommended move on the video.
 *
 * Pure logic is exposed as window.ScannerTest for node-based tests.
 * ⚠ Fair Play: using best-move hints during rated play violates chess.com /
 * lichess rules. This tool is for spectating, studying and post-game review.
 */
(function () {
    'use strict';

    // ------------------------------------------------------------------
    // Pure logic (tested in node)
    // ------------------------------------------------------------------
    const PIECE_CHARS = {
        K: '\u2654', Q: '\u2655', R: '\u2656', B: '\u2657', N: '\u2658', P: '\u2659',
        k: '\u265A', q: '\u265B', r: '\u265C', b: '\u265D', n: '\u265E', p: '\u265F',
    };

    function buildFen(grid, turn) {
        // grid: 8 rows (rank 8 -> rank 1) of 8 chars, '.' = empty
        const rows = grid.map(row => {
            let out = '', empty = 0;
            for (const c of row) {
                if (c === '.' || c === '') empty++;
                else { if (empty) { out += empty; empty = 0; } out += c; }
            }
            if (empty) out += empty;
            return out;
        });
        return rows.join('/') + ` ${turn === 'b' ? 'b' : 'w'} - - 0 1`;
    }

    function isValidFen(fen) {
        const placement = fen.split(' ')[0];
        const rows = placement.split('/');
        if (rows.length !== 8) return false;
        let wk = 0, bk = 0, wp = 0, bp = 0, wTotal = 0, bTotal = 0;
        for (const row of rows) {
            let width = 0;
            for (const ch of row) {
                if (ch >= '1' && ch <= '8') { width += +ch; continue; }
                if (!PIECE_CHARS[ch]) return false;
                width++;
                if (ch === 'K') wk++;
                else if (ch === 'k') bk++;
                else if (ch === 'P') wp++;
                else if (ch === 'p') bp++;
                if (ch === ch.toUpperCase()) wTotal++; else bTotal++;
            }
            if (width !== 8) return false;
        }
        return wk === 1 && bk === 1 && wp <= 8 && bp <= 8 && wTotal <= 16 && bTotal <= 16;
    }

    // ------------------------------------------------------------------
    // Template bank
    // ------------------------------------------------------------------
    const TYPES = ['K', 'Q', 'R', 'B', 'N', 'P', 'k', 'q', 'r', 'b', 'n', 'p'];
    const TPL_SIZE = 24;          // template resolution (24x24 gray)
    const PATCH_SIZE = 32;        // sampling resolution per square

    let templates = null;         // [{char, data: Float32Array normalized}]

    function renderGlyph(ctx, char, x, y, size, dark) {
        ctx.font = `${Math.floor(size * 0.92)}px "Segoe UI Symbol", "Noto Sans Symbols 2", serif`;
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillStyle = dark ? '#3a3a3a' : '#f7f7f7';
        ctx.strokeStyle = dark ? '#0e0e0e' : '#4a4a4a';
        ctx.lineWidth = Math.max(1.2, size * 0.05);
        ctx.strokeText(char, x, y);
        ctx.fillText(char, x, y);
    }

    function buildDefaultTemplates() {
        templates = [];
        for (const char of TYPES) {
            const dark = char === char.toLowerCase();
            for (const bg of ['#f0d9b5', '#b58863']) {   // classic light/dark squares
                const c = document.createElement('canvas');
                c.width = c.height = TPL_SIZE;
                const ctx = c.getContext('2d', { willReadFrequently: true });
                ctx.fillStyle = bg;
                ctx.fillRect(0, 0, TPL_SIZE, TPL_SIZE);
                renderGlyph(ctx, PIECE_CHARS[char], TPL_SIZE / 2, TPL_SIZE / 2 + 1, TPL_SIZE, dark);
                const d = ctx.getImageData(0, 0, TPL_SIZE, TPL_SIZE).data;
                templates.push({ char, data: normalize(toGray(d)) });
            }
        }
    }

    function toGray(imgData) {
        const g = new Float32Array(TPL_SIZE * TPL_SIZE);
        for (let i = 0; i < g.length; i++) {
            g[i] = 0.299 * imgData[i * 4] + 0.587 * imgData[i * 4 + 1] + 0.114 * imgData[i * 4 + 2];
        }
        return g;
    }

    function normalize(arr) {
        let mean = 0;
        for (const v of arr) mean += v;
        mean /= arr.length;
        let varSum = 0;
        for (const v of arr) varSum += (v - mean) * (v - mean);
        const std = Math.sqrt(varSum) || 1;
        return arr.map(v => (v - mean) / std);
    }

    function ncc(a, b) {
        let s = 0;
        for (let i = 0; i < a.length; i++) s += a[i] * b[i];
        return s / a.length;
    }

    // Teach-mode bank persisted in localStorage: {char: [dataURL,...]}
    function loadTaught() {
        try { return JSON.parse(localStorage.getItem('scanner_templates') || '{}'); }
        catch (e) { return {}; }
    }
    function saveTaught(bank) {
        try { localStorage.setItem('scanner_templates', JSON.stringify(bank)); } catch (e) { /* noop */ }
    }
    let taughtBank = loadTaught();
    let taughtVectors = null;     // [{char, data}] decoded lazily

    function decodeTaught() {
        taughtVectors = [];
        for (const char of Object.keys(taughtBank)) {
            for (const url of taughtBank[char]) {
                const img = new Image();
                // dataURL — decode synchronously-enough via draw after load; store promise-less fallback
                taughtVectors.push({ char, url, data: null, img });
            }
        }
        const jobs = taughtVectors.filter(v => !v.data).map(v => new Promise(res => {
            v.img.onload = () => {
                const c = document.createElement('canvas');
                c.width = c.height = TPL_SIZE;
                const ctx = c.getContext('2d', { willReadFrequently: true });
                ctx.drawImage(v.img, 0, 0, TPL_SIZE, TPL_SIZE);
                v.data = normalize(toGray(ctx.getImageData(0, 0, TPL_SIZE, TPL_SIZE).data));
                res();
            };
            v.img.onerror = () => res();
            v.img.src = v.url;
        }));
        return Promise.all(jobs);
    }

    // ------------------------------------------------------------------
    // State
    // ------------------------------------------------------------------
    const S = {
        stream: null, running: false, calibrated: false,
        rect: null,                 // {x,y,w,h} in video intrinsic pixels
        orientation: 'w',           // 'w' = white at bottom of the screen
        turn: 'w',
        lastFen: null, lastAnalyzedAt: 0, analyzing: false,
        bestMove: null,             // {from,to,san,evalCp}
        evalCp: null,
        video: null, media: null, mediaW: 0, mediaH: 0, isImage: false,
        canvas: null, overlay: null, work: null,
        loopTimer: null, teachingChar: null,
        fpsHint: 450,
    };

    const $ = id => document.getElementById(id);

    // Media switch: register the active media element (video OR screenshot image)
    // and reset calibration state. (v1.14.1: these two functions were previously
    // called but never defined — share picker worked, then ReferenceError killed
    // the scanner silently.)
    function useMedia(media, w, h, isImage) {
        S.media = media; S.mediaW = w || 0; S.mediaH = h || 0; S.isImage = !!isImage;
        S.rect = null; S.calibrated = false; S.lastFen = null;
        S.bestMove = null; S.evalCp = null; S.invalidStreak = 0;
        const video = $('scan-video'), img = $('scan-img');
        if (!media) { return; }
        if (isImage) { if (img) img.style.display = 'block'; if (video) video.style.display = 'none'; }
        else { if (video) video.style.display = 'block'; if (img) img.style.display = 'none'; }
    }

    // Screenshot fallback (mobile / no getDisplayMedia): same pipeline, static frame
    function startFromImage(file) {
        if (S.stream) { S.stream.getTracks().forEach(t => t.stop()); S.stream = null; }
        if (S.loopTimer) { clearInterval(S.loopTimer); S.loopTimer = null; }
        const url = URL.createObjectURL(file);
        const img = $('scan-img');
        img.onload = async () => {
            URL.revokeObjectURL(url);
            useMedia(img, img.naturalWidth || 1280, img.naturalHeight || 720, true);
            S.canvas = document.createElement('canvas');
            S.canvas.width = S.mediaW;
            S.canvas.height = S.mediaH;
            S.work = document.createElement('canvas');
            S.work.width = S.work.height = PATCH_SIZE;
            buildDefaultTemplates();
            await decodeTaught();
            S.running = true;
            $('scan-start').disabled = true;
            $('scan-stop').disabled = false;
            $('scan-calib-hint').style.display = 'block';
            setStatus('ภาพพร้อม — ลากกรอบครอบกระดานบนภาพ (มุมซ้ายบน → มุมขวาล่าง) · ลูกศร best move จะวาดบนภาพพรีวิวนี้');
            drawOverlay();
        };
        img.onerror = () => setStatus('อ่านรูปไม่สำเร็จ — ลองแคปหน้าจอใหม่ (ไฟล์ .png/.jpg)');
        img.src = url;
    }

    // ------------------------------------------------------------------
    // Capture + calibration
    // ------------------------------------------------------------------
    async function startCapture() {
        if (!window.isSecureContext) { setStatus('จับหน้าจอต้องเปิดผ่าน HTTPS เท่านั้น'); return; }
        if (!navigator.mediaDevices || typeof navigator.mediaDevices.getDisplayMedia !== 'function') {
            setStatus('เบราว์เซอร์นี้จับหน้าจอสดไม่ได้ (มือถือ/แท็บเล็ตไม่รองรับ) — กด "\uD83D\uDCF7 จากภาพหน้าจอ" แล้วเลือกรูปแคปแทน ใช้งานเหมือนกันทุกอย่าง');
            return;
        }
        try {
            S.stream = await navigator.mediaDevices.getDisplayMedia({ video: { frameRate: 8 }, audio: false });
        } catch (e) { setStatus('ปฏิเสธการจับหน้าจอ: ' + e.message); return; }
        const video = $('scan-video');
        video.srcObject = S.stream;
        await video.play();
        useMedia(video, video.videoWidth || 1280, video.videoHeight || 720, false);
        S.stream.getVideoTracks()[0].addEventListener('ended', stopScan);
        S.canvas = document.createElement('canvas');
        S.canvas.width = S.mediaW;
        S.canvas.height = S.mediaH;
        S.work = document.createElement('canvas');
        S.work.width = S.work.height = PATCH_SIZE;
        buildDefaultTemplates();
        await decodeTaught();
        S.running = true;
        $('scan-start').disabled = true;
        $('scan-stop').disabled = false;
        $('scan-calib-hint').style.display = 'block';
        setStatus('ขั้น 2/3: ลากกรอบครอบกระดานบนภาพ (มุมซ้ายบน → มุมขวาล่าง) — ปล่อยเมาส์ = เริ่มอ่านทันที · ลูกศร best move จะวาดบนภาพพรีวิวนี้');
        S.loopTimer = setInterval(detectLoop, S.fpsHint);
    }

    function stopScan() {
        S.running = false;
        if (S.loopTimer) clearInterval(S.loopTimer);
        if (S.stream) S.stream.getTracks().forEach(t => t.stop());
        S.stream = null; S.calibrated = false; S.bestMove = null; S.evalCp = null;
        useMedia($('scan-video'), 0, 0, false);
        $('scan-start').disabled = false;
        $('scan-stop').disabled = true;
        $('scan-calib-hint').style.display = 'none';
        setStatus('หยุดสแกนแล้ว');
        drawOverlay();
    }

    // Drag-to-calibrate on the video element
    function bindCalibration() {
        const video = $('scan-video');
        let dragStart = null;
        video.addEventListener('mousedown', e => {
            if (!S.running || S.teachingChar) return;
            const r = video.getBoundingClientRect();
            dragStart = { x: e.clientX - r.left, y: e.clientY - r.top };
        });
        video.addEventListener('mouseup', e => {
            if (!dragStart || !S.running || S.teachingChar) return;
            const r = video.getBoundingClientRect();
            const end = { x: e.clientX - r.left, y: e.clientY - r.top };
            const vx = video.videoWidth / r.width, vy = video.videoHeight / r.height;
            const x1 = Math.max(0, Math.min(dragStart.x, end.x) * vx);
            const y1 = Math.max(0, Math.min(dragStart.y, end.y) * vy);
            const x2 = Math.min(video.videoWidth, Math.max(dragStart.x, end.x) * vx);
            const y2 = Math.min(video.videoHeight, Math.max(dragStart.y, end.y) * vy);
            if (x2 - x1 > 40 && y2 - y1 > 40) {
                S.rect = { x: x1, y: y1, w: x2 - x1, h: y2 - y1 };
                S.calibrated = true;
                setStatus('กรอบพร้อม — เริ่มอ่านกระดาน (แตะปุ่ม ♟ แล้วคลิกช่องหมากบนภาพเพื่อสอนสกินของคุณ)');
                if (S.isImage) detectLoop();
            }
            dragStart = null;
            drawOverlay();
        });
    }

    // ------------------------------------------------------------------
    // Detection
    // ------------------------------------------------------------------
    function squareRect(i) {
        const sq = PATCH_SIZE;
        const col = i % 8, row = Math.floor(i / 8);   // row 0 = top of the frame
        return { x: col * sq, y: row * sq };
    }

    function readSquare(sx, sy) {
        // Extract PATCH_SIZE x PATCH_SIZE gray from the frozen snapshot canvas
        const w = S.rect.w / 8, h = S.rect.h / 8;
        const wctx = S.work.getContext('2d', { willReadFrequently: true });
        wctx.clearRect(0, 0, PATCH_SIZE, PATCH_SIZE);
        wctx.drawImage(S.canvas, sx, sy, w, h, 0, 0, PATCH_SIZE, PATCH_SIZE);
        const d = wctx.getImageData(0, 0, PATCH_SIZE, PATCH_SIZE).data;
        const g = new Float32Array(PATCH_SIZE * PATCH_SIZE);
        for (let i = 0; i < g.length; i++) {
            g[i] = 0.299 * d[i * 4] + 0.587 * d[i * 4 + 1] + 0.114 * d[i * 4 + 2];
        }
        return g;
    }

    function squareStats(g) {
        // background = border ring (outer 15%), piece = inner 50%
        const n = PATCH_SIZE, inner0 = Math.floor(n * 0.25), inner1 = Math.ceil(n * 0.75);
        let bgSum = 0, bgN = 0;
        for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
            if (x < inner0 || x >= inner1 || y < inner0 || y >= inner1) { bgSum += g[y * n + x]; bgN++; }
        }
        const bg = bgSum / bgN;
        let diffN = 0, diffSum = 0, maxDiff = 0;
        for (let y = inner0; y < inner1; y++) for (let x = inner0; x < inner1; x++) {
            const d = Math.abs(g[y * n + x] - bg);
            if (d > 38) { diffN++; diffSum += d; if (d > maxDiff) maxDiff = d; }
        }
        const innerN = (inner1 - inner0) * (inner1 - inner0);
        return { bg, ratio: diffN / innerN, contrast: diffN ? diffSum / diffN : 0, maxDiff };
    }

    function patchVector(g, bg) {
        // normalized after background suppression (bg flattening improves NCC)
        const v = new Float32Array(g.length);
        for (let i = 0; i < g.length; i++) v[i] = Math.max(0, Math.abs(g[i] - bg));
        return normalize(v);
    }

    function classify(grid32, bg) {
        const v = patchVector(grid32, bg);
        const low = normalize(downsample(v));
        let best = { char: null, score: -1 };
        const bank = [];
        if (templates) for (const t of templates) bank.push(t);
        if (taughtVectors) for (const t of taughtVectors) if (t.data) bank.push({ char: t.char, data: t.data });
        for (const t of bank) {
            const s = ncc(low, normalize(downsample(t.data)));
            if (s > best.score) best = { char: t.char, score: s };
        }
        return best;
    }

    function downsample(v) {
        const out = new Float32Array(TPL_SIZE * TPL_SIZE);
        const f = PATCH_SIZE / TPL_SIZE;
        for (let y = 0; y < TPL_SIZE; y++) for (let x = 0; x < TPL_SIZE; x++) {
            out[y * TPL_SIZE + x] = v[Math.floor(y * f) * PATCH_SIZE + Math.floor(x * f)];
        }
        return out;
    }

    function detectLoop() {
        if (!S.running || !S.calibrated || !S.media) return;
        if (!S.isImage && S.media.readyState < 2) return;
        const ctx = S.canvas.getContext('2d', { willReadFrequently: true });
        ctx.drawImage(S.media, 0, 0, S.canvas.width, S.canvas.height);
        let passBest = 0;
        const rows = [];
        for (let row = 0; row < 8; row++) {
            const cells = [];
            for (let col = 0; col < 8; col++) {
                // orientation: white at bottom => detection row 0 is rank 8
                const sx = S.rect.x + col * (S.rect.w / 8);
                const sy = S.rect.y + row * (S.rect.h / 8);
                const g = readSquare(sx, sy);
                const st = squareStats(g);
                let ch = '.';
                if (st.ratio > 0.10 && st.contrast > 45 && st.maxDiff > 70) {
                    const c = classify(g, st.bg);
                    if (c.char && c.score > 0.25) { ch = c.char; passBest = Math.max(passBest, c.score); }
                }
                cells.push(ch);
            }
            rows.push(cells);
        }
        // convert to rank8->rank1 grid from White's perspective
        let grid;
        if (S.orientation === 'w') grid = rows;
        else grid = rows.slice().reverse().map(r => r.slice().reverse());
        const fen = buildFen(grid, S.turn);
        if (!isValidFen(fen)) {
            S.invalidStreak = (S.invalidStreak || 0) + 1;
            renderMiniGrid(grid);
            setStatus(invalidMsg(fenDiag(grid), S.invalidStreak, passBest));
            const tp = $('scan-teach-picker');
            if (tp) tp.classList.toggle('teach-attention', S.invalidStreak >= 2);
            return;
        }
        S.invalidStreak = 0;
        const tp2 = $('scan-teach-picker');
        if (tp2) tp2.classList.remove('teach-attention');
        if (fen !== S.lastFen) {
            S.lastFen = fen;
            $('scan-fen').textContent = fen;
            renderMini(fen);
            analyzeFen(fen);
        }
        drawOverlay();
    }

    // ------------------------------------------------------------------
    // Analysis (existing server endpoints)
    // ------------------------------------------------------------------
    async function analyzeFen(fen) {
        if (S.analyzing) return;
        S.analyzing = true;
        try {
            const res = await fetch('/api/bot/move', {
                method: 'POST', headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ fen, moves: [], personality: 'stockfish', depth: 6, elo: 2850 })
            });
            if (res.ok) {
                const d = await res.json();
                if (d.move && d.fen_after) {
                    S.bestMove = { from: d.move.slice(0, 2), to: d.move.slice(2, 4), san: d.san, uci: d.move };
                    S.evalCp = typeof d.eval_cp === 'number' ? d.eval_cp : null;
                    $('scan-best').textContent = `♞ ${d.san} (${d.move})`;
                    $('scan-comment').textContent = d.comment || '';
                    updateEvalBar();
                    drawOverlay();
                }
            } else {
                setStatus('Stockfish ตอบผิดพลาด (HTTP ' + res.status + ') — รอสักครู่แล้วลองใหม่อัตโนมัติ');
            }
        } catch (e) { setStatus('เชื่อมเซิร์ฟเวอร์ไม่ได้: ' + e.message + ' — จะลองใหม่อัตโนมัติ'); }
        S.analyzing = false;
    }

    function updateEvalBar() {
        const el = $('scan-eval-fill'), txt = $('scan-eval-text');
        if (S.evalCp === null) return;
        // logistic to [0,1] white share, 300cp ~ 85%
        const share = 1 / (1 + Math.exp(-S.evalCp / 300));
        el.style.width = (share * 100).toFixed(1) + '%';
        const pawns = (S.evalCp / 100).toFixed(1);
        txt.textContent = (S.evalCp >= 0 ? '+' : '') + pawns;
        txt.style.color = S.evalCp >= 0 ? '#e2e8f0' : '#f87171';
    }

    // ------------------------------------------------------------------
    // Overlay (frame grid + best-move arrow)
    // ------------------------------------------------------------------
    function drawOverlay() {
        const oc = $('scan-overlay');
        if (!oc || !S.media || !S.mediaW) return;
        oc.width = S.media.clientWidth; oc.height = S.media.clientHeight;
        const ctx = oc.getContext('2d');
        ctx.clearRect(0, 0, oc.width, oc.height);
        const vx = oc.width / S.mediaW, vy = oc.height / S.mediaH;
        if (!S.rect) return;
        const rx = S.rect.x * vx, ry = S.rect.y * vy, rw = S.rect.w * vx, rh = S.rect.h * vy;
        ctx.strokeStyle = 'rgba(56,189,248,0.9)';
        ctx.lineWidth = 2;
        ctx.strokeRect(rx, ry, rw, rh);
        ctx.strokeStyle = 'rgba(56,189,248,0.25)';
        ctx.lineWidth = 1;
        for (let i = 1; i < 8; i++) {
            ctx.beginPath(); ctx.moveTo(rx + rw * i / 8, ry); ctx.lineTo(rx + rw * i / 8, ry + rh); ctx.stroke();
            ctx.beginPath(); ctx.moveTo(rx, ry + rh * i / 8); ctx.lineTo(rx + rw, ry + rh * i / 8); ctx.stroke();
        }
        if (S.bestMove) drawArrow(ctx, rx, ry, rw, rh, S.bestMove.from, S.bestMove.to);
    }

    function drawArrow(ctx, rx, ry, rw, rh, from, to) {
        const cw = rw / 8, chh = rh / 8;
        // screen row/col from algebraic square honoring board orientation
        function sqRect(square) {
            let file = square.charCodeAt(0) - 97, rank = +square[1] - 1;   // 0-based, rank0 = rank1 (white bottom)
            let col = file, row = 7 - rank;
            if (S.orientation === 'b') { col = 7 - col; row = 7 - row; }
            return { cx: rx + col * cw + cw / 2, cy: ry + row * chh + chh / 2 };
        }
        const a = sqRect(from), b = sqRect(to);
        const good = (S.evalCp === null) || S.evalCp >= 0;
        ctx.strokeStyle = good ? 'rgba(74,222,128,0.85)' : 'rgba(248,113,113,0.85)';
        ctx.fillStyle = ctx.strokeStyle;
        ctx.lineWidth = Math.max(4, cw * 0.16);
        ctx.lineCap = 'round';
        const dx = b.cx - a.cx, dy = b.cy - a.cy;
        const len = Math.hypot(dx, dy) || 1;
        const ux = dx / len, uy = dy / len;
        const start = { x: a.cx + ux * cw * 0.25, y: a.cy + uy * chh * 0.25 };
        const end = { x: b.cx - ux * cw * 0.28, y: b.cy - uy * chh * 0.28 };
        ctx.beginPath(); ctx.moveTo(start.x, start.y); ctx.lineTo(end.x, end.y); ctx.stroke();
        // arrowhead
        const hs = Math.max(9, cw * 0.42);
        const ang = Math.atan2(dy, dx);
        ctx.beginPath();
        ctx.moveTo(end.x, end.y);
        ctx.lineTo(end.x - hs * Math.cos(ang - 0.5), end.y - hs * Math.sin(ang - 0.5));
        ctx.lineTo(end.x - hs * Math.cos(ang + 0.5), end.y - hs * Math.sin(ang + 0.5));
        ctx.closePath(); ctx.fill();
    }

    // ------------------------------------------------------------------
    // Mini board + teach mode + misc UI
    // ------------------------------------------------------------------
    // --- v1.14.1: live diagnostics so the user never sees a silent scanner ---
    function fenDiag(grid) {
        let pieces = 0, wk = 0, bk = 0;
        for (const row of grid) for (const c of row) {
            if (c && c !== '.') { pieces++; if (c === 'K') wk++; if (c === 'k') bk++; }
        }
        return { pieces, wk, bk };
    }

    function invalidMsg(diag, streak, bestScore) {
        const base = 'อ่านได้ ' + diag.pieces + '/32 หมาก (♔x' + diag.wk + ' ♚x' + diag.bk + ')' +
            (bestScore ? ' · match สูงสุด ' + bestScore.toFixed(2) : '');
        if (diag.pieces === 0) return base + ' — กรอบยังไม่ครอบกระดาน หรือภาพว่าง/ดำ: ลากกรอบใหม่บนภาพพรีวิว';
        if (diag.wk < 1 || diag.bk < 1) return base + ' — ไม่เห็นพระครบสองฝั่ง: ลากกรอบให้ครอบกระดานทั้งใบ (รวมช่องพระ)';
        if (streak >= 2) return base + ' — สกินเว็บ (chess.com/lichess) ไม่ตรง template มาตรฐาน: ใช้ Teach Mode ด้านล่าง — กดปุ่มตัวหมาก แล้วคลิกช่องจริงบนภาพ 2-3 ช่อง';
        return base + ' — กำลังปรับความเสถียร…';
    }

    function renderMiniGrid(grid) {
        const place = grid.map(row => {
            let out = '', e = 0;
            for (const c of row) { if (c === '.') e++; else { if (e) { out += e; e = 0; } out += c; } }
            if (e) out += e;
            return out;
        }).join('/');
        renderMini(place + ' w - - 0 1');
    }

    function renderMini(fen) {
        const el = $('scan-mini');
        if (!el) return;
        const placement = fen.split(' ')[0].split('/');
        let html = '';
        for (let r = 0; r < 8; r++) {
            let file = 0;
            for (const ch of placement[r]) {
                if (ch >= '1' && ch <= '8') { for (let i = 0; i < +ch; i++) { html += miniCell(r, file, ''); file++; } }
                else { html += miniCell(r, file, PIECE_CHARS[ch] || '?'); file++; }
            }
        }
        el.innerHTML = html;
    }
    function miniCell(r, f, glyph) {
        const light = (r + f) % 2 === 0;
        const bg = light ? '#f0d9b5' : '#b58863';
        const col = glyph ? (glyph.charCodeAt(0) > 0x2659 ? '#111' : '#fafafa') : 'transparent';
        return `<div style="width:22px;height:22px;display:flex;align-items:center;justify-content:center;background:${bg};color:${col};font-size:17px;line-height:1;">${glyph}</div>`;
    }

    function bindTeach() {
        const picker = $('scan-teach-picker');
        if (!picker) return;
        picker.innerHTML = TYPES.map(c =>
            `<button class="btn btn-secondary" data-t="${c}" style="padding:2px 8px; font-size:16px;">${PIECE_CHARS[c]}</button>`).join('');
        picker.addEventListener('click', e => {
            const b = e.target.closest('button[data-t]');
            if (!b) return;
            S.teachingChar = b.dataset.t;
            setStatus(`คลิก "ช่องกระดานที่มีหมาก ${PIECE_CHARS[S.teachingChar]}" บนภาพ (คลิกหลาย ๆ ช่องเพื่อความแม่น)`);
        });
        const wrap = $('scan-video-wrap');
        wrap.addEventListener('click', (ev) => {
            if (!S.teachingChar || !S.calibrated || !S.media) return;
            if (!S.isImage && S.media.readyState < 2) return;
            const r = S.media.getBoundingClientRect();
            const px = (ev.clientX - r.left) * S.mediaW / r.width;
            const py = (ev.clientY - r.top) * S.mediaH / r.height;
            if (px < S.rect.x || py < S.rect.y || px > S.rect.x + S.rect.w || py > S.rect.y + S.rect.h) return;
            const w = S.rect.w / 8, h = S.rect.h / 8;
            const col = Math.floor((px - S.rect.x) / w), row = Math.floor((py - S.rect.y) / h);
            const c = document.createElement('canvas');
            c.width = c.height = PATCH_SIZE;
            const ctx = c.getContext('2d');
            ctx.drawImage(S.canvas || S.media, S.rect.x + col * w, S.rect.y + row * h, w, h, 0, 0, PATCH_SIZE, PATCH_SIZE);
            const bank = loadTaught();
            (bank[S.teachingChar] = bank[S.teachingChar] || []).push(c.toDataURL());
            saveTaught(bank);
            taughtBank = bank;
            decodeTaught().then(() => {
                const count = (bank[S.teachingChar] || []).length;
                setStatus(`สอน ${PIECE_CHARS[S.teachingChar]} แล้ว (${count} ตัวอย่าง) — คลิกต่อได้ หรือกดปุ่มอื่น`);
                if (S.isImage && S.calibrated) detectLoop();
            });
        });
        const clearBtn = $('scan-teach-clear');
        if (clearBtn) clearBtn.addEventListener('click', () => {
            saveTaught({}); taughtBank = {}; taughtVectors = null;
            setStatus('ลบ template ที่สอนไว้ทั้งหมด (กลับไปใช้ Unicode default)');
        });
    }

    function setStatus(msg) { const el = $('scan-status'); if (el) el.textContent = msg; }

    function bindUI() {
        $('scan-start').addEventListener('click', startCapture);
        $('scan-stop').addEventListener('click', stopScan);
        $('scan-turn').addEventListener('change', e => { S.turn = e.target.value; S.lastFen = null; });
        $('scan-orient').addEventListener('change', e => { S.orientation = e.target.value; S.lastFen = null; });
        window.addEventListener('resize', drawOverlay);
        const upBtn = $('scan-upload'), fileInput = $('scan-file');
        if (upBtn && fileInput) {
            upBtn.addEventListener('click', () => fileInput.click());
            fileInput.addEventListener('change', e => {
                if (e.target.files && e.target.files[0]) startFromImage(e.target.files[0]);
                e.target.value = '';
            });
        }
        document.addEventListener('paste', e => {
            const modal = document.getElementById('scan-modal');
            if (!modal || !modal.classList.contains('active')) return;
            const files = (e.clipboardData || {}).files;
            if (files && files[0] && /^image\//.test(files[0].type)) startFromImage(files[0]);
        });
        bindCalibration();
        bindTeach();
    }

    // open/close modal wiring is done by index.html (same pattern as other modals)

    window.LiveScanner = { startCapture, stopScan, bindUI, S };
    window.ScannerTest = { buildFen, isValidFen, TYPES, PIECE_CHARS, fenDiag, invalidMsg };
})();
