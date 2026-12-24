# ♟️ Gambit Master: Top Style Chess & AI Training Lab

**v1.22** · Live (Vercel, auto-deploy on merge to `main`): **https://chess-app-virid-six.vercel.app** · FastAPI server + fully self-contained JS offline fallback engine — **installable PWA: plays fully offline** (service worker caches the app shell; the embedded JS engine takes over bot moves when the API is unreachable)

A feature-packed chess game built specifically for tactical gambit play, custom AI bot training — and playing against the greatest players of all time.

## 🌟 Key Features

### 1. ⚔️ Top Gambit Openings Database & Repertoire
Includes complete opening theory, strategic ideas, key tactical targets, and famous traps for the top gambits:
* **Top White Gambits**:
  * **King's Gambit** (`1. e4 e5 2. f4`) - The romantic immortal classic.
  * **Queen's Gambit** (`1. d4 d5 2. c4`) - World championship standard.
  * **Evans Gambit** (`1. e4 e5 2. Nf3 Nc6 3. Bc4 Bc5 4. b4`) - Morphy & Kasparov's tactical weapon.
  * **Danish Gambit** (`1. e4 e5 2. d4 exd4 3. c3 dxc3 4. Bc4 cxb2 5. Bxb2`) - Double pawn sacrifice for laser bishops.
  * **Vienna Gambit** (`1. e4 e5 2. Nc3 Nf6 3. f4`) - Steinitz's central strike.
  * **Smith-Morra Gambit** (`1. e4 c5 2. d4 cxd4 3. c3`) - Sicilian defense destroyer.
  * **Scotch Gambit** (`1. e4 e5 2. Nf3 Nc6 3. d4 exd4 4. Bc4`) - Rapid development against e5.
  * **Blackmar-Diemer Gambit** (`1. d4 d5 2. e4 dxe4 3. Nc3 Nf6 4. f3`) - Aggressive 1.d4 bloodbath.
  * **Halloween Gambit** (`1. e4 e5 2. Nf3 Nc6 3. Nc3 Nf6 4. Nxe5!?`) - Shock value minor piece sacrifice.
  * **Alien Gambit** (`1. e4 c6 2. d4 d5 3. Nc3 dxe4 4. Nxe4 Nf6 5. Ng5 h6 6. Nxf7!!`) - Witty_Alien's brilliant knight sacrifice.
* **Top Black Counter-Gambits**:
  * **Stafford Gambit** (`1. e4 e5 2. Nf3 Nf6 3. Nxe5 Nc6 4. Nxc6 dxc6`) - Eric Rosen's viral trap ambush.
  * **Budapest Gambit** (`1. d4 Nf6 2. c4 e5 3. dxe5 Ng4`) - Sharp counterpunch against 1.d4.
  * **Benko Gambit** (`1. d4 Nf6 2. c4 c5 3. d5 b5`) - Long-term queenside pressure.
  * **Englund Gambit** (`1. d4 e5 2. dxe5 Nc6`) - Trick-filled trap machine.
  * **Latvian Gambit** (`1. e4 e5 2. Nf3 f5`) - Fearless inverted King's Gambit.
  * **Albin Countergambit** (`1. d4 d5 2. c4 e5 3. dxe5 d4`) - The Lasker underpromotion trap.

---

### 2. 🤖 The Bot Roster — five opponents (v1.17)

| Bot | What it is | Dial |
|---|---|---|
| 🤖 **Custom Trained AI** (default) | Arena champion with Gen-6 evolution-trained weights (see Training Lab) | Depth 1–5 |
| 🐐 **Magnus Carlsen (Style Clone)** | Built from **11,013 real Lichess games**: universal openings (1.e4/1.d4/1.c4/1.Nf3), fast castling, relentless endgame grinding | Depth 1–5 |
| ♞ **Stockfish 17 (Engine)** | The real GPL engine as a separate UCI process — **honest Elo dial 1320–2850**, full strength from 2800 up (beat chess.com Maximum 3200 in FT#7) | Elo + Depth |
| 🧠 **Maia-3 (Human-like AI)** | Neural network trained on millions of *human* games — realistic human mistakes and habits | Elo 500–2600 |
| ♞ **Bobby Fischer (All-Time Great)** | MIT-vendored [FischerBot](https://github.com/zoniin/FischerBot): opening book from **731 of his real games** (moves quoted with the real game!), own PVS engine, and a style model that never overrides tactics | Era: 1956 (~2100) → 1958 GM (~2400) → 1963 11-0 (~2650) → 1972 World Champion (~2800) |

Unknown/retired personality ids (e.g. stale localStorage) fall back to Custom Trained. The offline JS engine mirrors the exact same roster.

---

### 3. 🧬 AI Bot Training Lab (Self-Play Reinforcement Learning)
* **Evolutionary Self-Play Tournament**: Pits mutated candidate evaluators across top gambit positions (King's Gambit, Evans, Danish, Stafford, Alien, etc.).
* **Tunable Parameters**: Automatically optimizes piece mobility, king attack pressure, king safety (pawn shield), center control, open files, and sacrifice valuation.
* **Interactive Real-Time Dashboard**: Watch training progress, generations, win rates, and live weights via WebSockets!
* **CLI Training**: Run `python3 train.py --generations 5 --depth 2` directly from your terminal.
* **Per-Personality Training**: `python3 train.py --personality tal` tunes a specific style and saves to `weights/trained_<id>.json` (auto-loaded by the server).

---

### 3c. 🏆 Historical: Arena Era & Selection (Nov 2026)

An early 279-game double round-robin over 8 styles + per-style verification gates produced the
evolution-trained weights still in use today (Gen-6 on Custom Trained & Carlsen). In v1.16 the
roster was deliberately pruned to the final four plus Fischer in v1.17 — the retired styles
(Tal, Morphy, Kasparov, Trap Master, Alien Gambit) remain in git history and as gambit *book*
entries only. Full logs: `tournament/`, `tournament_final/` (if present from local runs).

### 3b. ⚔️ Arena Tournament (`arena.py`)
Rank every playing style against every other style in a long-running double round-robin:
```bash
python3 arena.py --hours 24 --depth 3          # full 24-hour arena (checkpointed after every game)
python3 arena.py --resume --hours 24           # continue a previous run with ratings intact
```
* **Elo + W-D-L standings** recalculated after each game in `tournament/standings.json`.
* Every game recorded in `tournament/games.jsonl`; 8 signature gambit openings rotate per cycle, colors balanced.
* Ply-capped games are adjudicated by a **neutral** evaluator (no style bias).


---

### 3d. 🧪 Field Tests — the ledger (FT#1–FT#14)

Real opponents, real stakes: every user match is analyzed root-cause-first and recorded in
`analysis/FIELD_TESTS.md` (full PGNs + reports in `analysis/`).

| # | Opponent | Result |
|---|---|---|
| 1–3 | Early engine era (Hikaru 2820, SF 2820) | 0–5, 6-2-2, 0–10 → engine fixes shipped |
| 5 | chess.com SF@2820 (rematch) | Loss → fixed (v1.14.2 honest strength) |
| 6–7 | Hikaru 2820 · chess.com Maximum 3200 | **Won both** after v1.14.2 |
| 8–12 | chess.com blitz (human + bot) | Losses → v1.15.1 speed (2.7–3.5×), v1.15.2 repetition rule, v1.15.3 history replay (no engine bugs found) |
| 13 | **Bobby Fischer 1972 vs Custom Trained (20 games)** | **Fischer 20–0** (all checkmates) |
| 14 | **Fischer 1972 vs Stockfish 17 full strength (20 games)** | **SF17 20–0** (all checkmates) |

Confirmed strength ladder: **Gen-6 ≪ FischerBot(1972) ≪ SF17 (max dial) ≈ chess.com 3200**.

---

### 4. 📊 Game Review & Precision Accuracy Analysis
* **Full-Game Post-Mortem**: Analyzes games ply-by-ply comparing each move against the engine's best lines.
* **Accuracy Percentage (0–100%)**: Computes CAPS2-style win percentage preservation for White and Black.
* **Move Quality Classifications**:
  * 💎 **Brilliant (!!)**: Tactical piece sacrifice leading to a winning initiative.
  * ⭐ **Best Move (★)**: Engine's highest-scoring continuation.
  * ✨ **Excellent**: Very strong, natural tactical play.
  * 👍 **Good**: Solid move maintaining the evaluation.
  * 📖 **Book Move**: Matches established gambit opening theory.
  * ⚠️ **Inaccuracy (?!)**: Suboptimal play conceding minor pressure.
  * ❓ **Mistake (?)**: Concedes significant counterplay or drops advantage.
  * ❌ **Blunder (??)**: Severe error or tactical oversight.
* **Interactive Evaluation Graph**: Visualizes the flow of the game with color-coded classification markers. Clicking any point scrubs the board directly to that position.
* **Visual Best Move Hints**: Highlights the square and destination the player should have chosen to learn from mistakes.
* **"Next Key Move" Navigation**: Jump directly to blunders and turning points.

---

### 5. 🎮 Rich Interactive Chess UI
* **High-DPI Vector Pieces**: Crisp SVG pieces for all screen resolutions.
* **Interactive Board**: Click-to-move, legal move indicator dots, capture target rings, last move highlight, and king-in-check alerts.
* **Dynamic Evaluation Meter**: Live vertical centipawn evaluation bar.
* **Procedural Sound Engine**: Move, capture, check, and castling audio powered by the Web Audio API (zero external downloads needed).
* **Pawn Promotion Modal**: Queen, Rook, Bishop, Knight choices.
* **Move History**: Algebraic notation (SAN) tracking and FEN export.

---

## 🚀 How to Run

> **Deploying to static hosts (Vercel / Netlify / GitHub Pages)?** The Python engine cannot run there.
> Upload **`app/static/index.html` alone** — it is fully self-contained: it embeds a complete JavaScript
> chess engine (`offline_engine.js`) with the same 5-bot roster (incl. ♞ Bobby Fischer and Stockfish 17), gambit book,
> game review and offline training. Bot moves fall back to the JS engine automatically whenever the
> Python API is unreachable. For the full-strength Python search, WebSocket training dashboard and
> arena-trained weights, host the FastAPI server instead (Railway / Render / Fly.io / any VPS):
> `python main.py` (or `bash run.sh`). Live preview in Arena: the sandbox serves the same site on port 8000.

### Option 1: Quick Launch
```bash
chmod +x run.sh
./run.sh
```

### Option 2: Using uv or python
```bash
uv run python main.py
```
Then open your browser at **`http://127.0.0.1:8000`**.

---

## 🧪 Training the Bot from Command Line

```bash
python3 train.py --generations 5 --depth 2 --output weights/trained_bot.json
# Or tune one specific style from the current roster:
python3 train.py --personality trained --generations 6 --depth 2   # also: carlsen
```
The trained weights are automatically saved to `weights/trained_bot.json` (or `weights/trained_<id>.json` for a specific personality) and loaded by the server on the next bot move!

---

## 🧪 Test Suites

```bash
.venv/bin/python -m pytest tests/ -q          # 42 tests: engine, server API, maia3, stockfish, reviewer
node --test tests/theme.test.mjs tests/gameover.test.mjs \
     tests/promotion.test.mjs tests/offline_fallback.test.mjs   # 4 JS suites
```

---

## 📜 Licenses & Attribution

* **FischerBot** — vendored under `app/engine/fischerbot/`, MIT © 2025 FischerBot (see `app/engine/fischerbot/LICENSE`); book built from 731 real Bobby Fischer games.
* **Stockfish 17** — GPL binary shipped as an independent program under `app/engine/bin/` (see `bin/STOCKFISH_LICENSE.txt`), controlled via UCI.
* **Maia-3** — human-like NN weights under `models_maia/`, run via onnxruntime.
* Gambit theory/openings database and all training tooling — this repository.
