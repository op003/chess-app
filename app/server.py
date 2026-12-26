"""
FastAPI Server for Chess Gambit Game & AI Bot Training.
"""
import os
import json
import asyncio
import threading
from typing import Optional, List, Dict, Any
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
import chess

from app.engine.openings import GAMBITS, get_gambit_by_id
from app.engine.bot import ChessBot, BOT_PERSONALITIES
from app.engine.evaluator import Evaluator, EvalWeights
from app.engine.trainer import BotTrainer
from app.engine.reviewer import GameReviewer

app = FastAPI(title="Gambit Master Chess & AI Training Lab")

TRAINED_WEIGHTS_PATH = os.path.join(os.path.dirname(__file__), "..", "weights", "trained_bot.json")

# v1.18: optional admin gate for mutation endpoints (weights write, training start/stop).
# Set ADMIN_TOKEN in the hosting environment (Railway/Vercel) to require
#   header  X-Admin-Token: <token>   or   query  ?admin_token=<token>
# on every call that writes weights or launches training. When the variable is unset the
# API behaves exactly as before (open) so local/dev deployments keep working.
ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN")


def require_admin(request: Request) -> None:
    if not ADMIN_TOKEN:
        return
    provided = request.headers.get("x-admin-token") or request.query_params.get("admin_token")
    if provided != ADMIN_TOKEN:
        raise HTTPException(status_code=403, detail="Admin token required (X-Admin-Token)")
WEIGHTS_DIR = os.path.join(os.path.dirname(__file__), "..", "weights")

# In-memory bot instances per personality
bot_instances: Dict[str, ChessBot] = {}

def _personality_weights_path(personality_id: str) -> str:
    return os.path.join(WEIGHTS_DIR, f"trained_{personality_id}.json")


def _load_personality_weights(personality_id: str) -> Optional[EvalWeights]:
    """Loads evolution-trained weights for a personality if they exist on disk."""
    paths = [_personality_weights_path(personality_id)]
    if personality_id == "trained":
        paths.append(TRAINED_WEIGHTS_PATH)
    for path in paths:
        if os.path.exists(path):
            try:
                return EvalWeights.load(path)
            except Exception:
                pass
    return None


def _load_trained_weights() -> Optional[EvalWeights]:
    return _load_personality_weights("trained")


def get_or_create_bot(personality_id: str = "trained") -> ChessBot:
    if personality_id not in BOT_PERSONALITIES:
        personality_id = "trained"  # v1.16: retired ids fall back to the champion
    disk_weights = _load_personality_weights(personality_id)
    if personality_id not in bot_instances:
        bot_instances[personality_id] = ChessBot(personality_id, custom_weights=disk_weights)
    elif disk_weights is not None:
        bot_instances[personality_id].update_weights(disk_weights)
    return bot_instances[personality_id]


# In-memory HTTP training job state (fallback when WebSocket libraries are unavailable)
_training_lock = threading.Lock()
_active_http_trainer: Optional[BotTrainer] = None
_training_state: Dict[str, Any] = {
    "is_training": False,
    "state": "idle",
    "message": "Ready to train.",
    "progress": None,
    "weights": None,
    "error": None,
}


class MoveRequest(BaseModel):
    fen: str
    moves: List[str] = []
    personality: str = "trained"
    preferred_gambit: Optional[str] = None
    depth: int = 4
    custom_weights: Optional[Dict[str, Any]] = None
    # v1.10: Maia-3 Elo conditioning (500-2600, default 1000 — chess.com target band)
    elo: Optional[float] = None
    # v1.17: Bobby Fischer era dial (prodigy | grandmaster | champion | world)
    era: Optional[str] = None


class EvalRequest(BaseModel):
    fen: str
    personality: str = "trained"
    custom_weights: Optional[Dict[str, Any]] = None


# v1.23: Multi-PV / multi-line analysis request
class LinesRequest(BaseModel):
    fen: str
    lines: int = 3          # 1-5
    depth: int = 6          # 1-12 (SF hint via think-time floor)
    engine: str = "stockfish"   # "stockfish" | "maia"
    elo: Optional[float] = None


class WeightsUpdateRequest(BaseModel):
    weights: Dict[str, Any]


class TrainStartRequest(BaseModel):
    generations: int = 3
    depth: int = 2
    personality: str = "trained"


class ReviewRequest(BaseModel):
    moves: List[str]
    initial_fen: Optional[str] = None
    depth: int = 3


# ==================== API ENDPOINTS ====================

@app.get("/api/gambits")
def get_all_gambits():
    """Returns list and details of all top gambits."""
    return {"gambits": list(GAMBITS.values())}


@app.get("/api/gambits/{gambit_id}")
def get_single_gambit(gambit_id: str):
    gambit = get_gambit_by_id(gambit_id)
    if not gambit:
        raise HTTPException(status_code=404, detail="Gambit not found")
    return gambit


# Championship tournament (tournament_championship/, 1222 games, double round-robin):
# ranked all six styles 1-6. Bottom-3 (rosen_trap, tal, alien_gambit) are retired from
# the website roster; they stay in BOT_PERSONALITIES for training gates and arena runs.
# v1.11: + Stockfish 17 (real UCI engine, GPL, separate process).
# v1.19: + Garry Kasparov (style clone from 2,127 real OTB games + repertoire book).
# v1.20: + Mikhail Tal (style clone from 2,431 real OTB games + repertoire book) = 7 bots.
# v1.23: + /api/analysis/lines (Multi-PV SF17 / top-human Maia lines).
WEBSITE_ROSTER = ("trained", "carlsen", "kasparov", "tal", "maia3", "stockfish", "fischer")


@app.post("/api/analysis/lines")
def analysis_lines(req: LinesRequest):
    """v1.23: Multi-PV lines (Stockfish) or top-human candidate moves (Maia-3).

    Additive endpoint — /api/bot/move and every existing client stay untouched.
    Stockfish returns real Multi-PV lines (uci/san/line_san/eval_cp white-POV/depth);
    Maia returns its most-human candidate moves with probability shares (no search).
    """
    try:
        board = chess.Board(req.fen)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid FEN: {e}")
    n = max(1, min(5, req.lines))
    if req.engine == "maia":
        from app.engine.maia_bot import available as maia_available, top_human_lines, clamp_elo as maia_clamp
        if not maia_available():
            raise HTTPException(status_code=503, detail="Maia ONNX unavailable on this host")
        return top_human_lines(board, elo=maia_clamp(req.elo if req.elo is not None else 1000.0), lines=n)
    from app.engine.sf_bot import analyze_lines, available as sf_available
    if sf_available():
        return analyze_lines(board, elo=req.elo if req.elo is not None else 2000.0, lines=n)
    # graceful degradation: no SF binary on this host -> Maia's human lines
    from app.engine.maia_bot import available as maia_available, top_human_lines, clamp_elo as maia_clamp
    if maia_available():
        return top_human_lines(board, elo=maia_clamp(req.elo if req.elo is not None else 1000.0), lines=n)
    raise HTTPException(status_code=503, detail="No analysis engine available on this host")


@app.get("/api/health/maia3")
def health_maia3():
    """v1.10 ops check: is the Maia-3 ONNX engine usable on this host?"""
    from app.engine.maia_bot import MODEL_PATH, available, choose_maia_move
    import time as _time
    ok = available()
    out: Dict[str, Any] = {
        "onnxruntime_available": ok,
        "model_path_exists": os.path.exists(MODEL_PATH),
    }
    if ok:
        import chess as _chess
        t0 = _time.time()
        mv, info = choose_maia_move(_chess.Board(), elo=1000)
        out["sample_move"] = mv.uci() if mv else None
        out["latency_ms"] = round((_time.time() - t0) * 1000)
        out["wdl"] = info.get("wdl")
        out["status"] = "ok" if mv else "no_move"
    else:
        out["status"] = "fallback (onnxruntime or model missing)"
    return out


@app.get("/api/health/stockfish")
def health_stockfish():
    """v1.11 ops check: is the Stockfish 17 UCI engine usable on this host?"""
    from app.engine.sf_bot import SF_PATH, available, choose_sf_move
    import time as _time
    ok = available()
    out: Dict[str, Any] = {
        "binary_present": os.path.exists(SF_PATH),
        "engine_available": ok,
    }
    if ok:
        import chess as _chess
        t0 = _time.time()
        mv, info = choose_sf_move(_chess.Board(), elo=2000, movetime=0.3)
        out["sample_move"] = mv.uci() if mv else None
        out["latency_ms"] = round((_time.time() - t0) * 1000)
        out["sf_elo"] = info.get("sf_elo")
        out["status"] = "ok" if mv else "engine_error: " + str(info.get("error", ""))[:120]
    else:
        out["status"] = "fallback (binary missing or not executable)"
    return out


@app.get("/api/personalities")
def get_personalities():
    """Returns list of bot personalities with their descriptions and traits."""
    result = []
    for pid, p in BOT_PERSONALITIES.items():
        if pid not in WEBSITE_ROSTER:
            continue
        trained_weights = _load_personality_weights(pid)
        weights = trained_weights if trained_weights is not None else p["weights"]
        result.append({
            "id": p["id"],
            "name": p["name"],
            "avatar": p["avatar"],
            "avatar_url": p.get("avatar_url"),
            "description": p["description"],
            "preferred_gambits": p["preferred_gambits"],
            "default_depth": p["default_depth"],
            "has_trained_weights": trained_weights is not None,
            "weights": weights.to_dict()
        })
    return {"personalities": result}


@app.post("/api/bot/move")
def request_bot_move(req: MoveRequest):
    """
    Computes the bot's response move using opening gambit book or personality engine.
    """
    try:
        board = chess.Board(req.fen)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid FEN: {e}")

    if board.is_game_over():
        raise HTTPException(status_code=400, detail="Game is already over")

    bot = get_or_create_bot(req.personality)

    if req.custom_weights:
        try:
            bot = ChessBot(req.personality, custom_weights=EvalWeights.from_dict(req.custom_weights))
        except Exception:
            pass

    if req.preferred_gambit:
        bot.set_preferred_gambit(req.preferred_gambit)
    else:
        default_gambits = bot.personality.get("preferred_gambits") or []
        bot.set_preferred_gambit(default_gambits[0] if default_gambits else None)

    best_move, stats = bot.choose_move(
        board,
        depth=min(6, max(1, req.depth)),
        max_time=1.5,
        move_history=req.moves,
        maia_elo=((req.elo if req.elo is not None else 1000.0) if req.personality == "maia3" else None),
        sf_elo=((req.elo if req.elo is not None else 2000.0) if req.personality == "stockfish" else None),
        fischer_era=((req.era or "world") if req.personality == "fischer" else None)
    )

    if not best_move or best_move not in board.legal_moves:
        # Fallback to any legal move
        legal = list(board.legal_moves)
        if not legal:
            raise HTTPException(status_code=400, detail="No legal moves available")
        best_move = legal[0]

    san_move = board.san(best_move)
    board.push(best_move)

    # Dynamic commentary generator based on personality & gambit
    comment = stats.get("comment", "")
    if not comment:
        eval_score = stats.get("eval_cp", 0)
        p_name = bot.name.split()[0]
        if stats.get("is_book"):
            comment = f"Playing known {stats.get('gambit_name', 'gambit')} theory!"
        elif eval_score > 200:
            comment = f"{p_name}: 'My pieces are swarming your position. Feel the attack!'"
        elif eval_score < -200:
            comment = f"{p_name}: 'A worthy counterattack, but the battle is far from over!'"
        else:
            comment = f"{p_name}: 'Active play and piece pressure will decide this!'"

    return {
        "move": best_move.uci(),
        "san": san_move,
        "fen_after": board.fen(),
        "is_book": stats.get("is_book", False),
        "gambit_name": stats.get("gambit_name"),
        "eval_cp": stats.get("eval_cp", 0),
        "nodes": stats.get("nodes", 0),
        "depth": stats.get("depth", req.depth),
        "time": stats.get("time", 0.0),
        "comment": comment,
        # v1.10/v1.11: Maia-3 / Stockfish extras (None for other personalities)
        "maia_elo": stats.get("maia_elo"),
        "sf_elo": stats.get("sf_elo"),
        "wdl": stats.get("wdl")
    }


@app.post("/api/evaluate")
def evaluate_position(req: EvalRequest):
    """Evaluates the position and returns detailed breakdown."""
    try:
        board = chess.Board(req.fen)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid FEN: {e}")

    bot = get_or_create_bot(req.personality)
    evaluator = bot.evaluator
    if req.custom_weights:
        try:
            evaluator = Evaluator(EvalWeights.from_dict(req.custom_weights))
        except Exception:
            pass
    score_cp = evaluator.evaluate(board)

    # Material count
    white_mat = sum(len(board.pieces(pt, chess.WHITE)) * val for pt, val in [
        (chess.PAWN, 1), (chess.KNIGHT, 3), (chess.BISHOP, 3), (chess.ROOK, 5), (chess.QUEEN, 9)
    ])
    black_mat = sum(len(board.pieces(pt, chess.BLACK)) * val for pt, val in [
        (chess.PAWN, 1), (chess.KNIGHT, 3), (chess.BISHOP, 3), (chess.ROOK, 5), (chess.QUEEN, 9)
    ])

    return {
        "eval_cp": score_cp,
        "eval_pawns": round(score_cp / 100.0, 2),
        "turn": "white" if board.turn == chess.WHITE else "black",
        "is_check": board.is_check(),
        "is_checkmate": board.is_checkmate(),
        "is_stalemate": board.is_stalemate(),
        "material_diff": white_mat - black_mat,
        "white_material": white_mat,
        "black_material": black_mat
    }


@app.get("/api/weights/trained")
def get_trained_weights():
    if os.path.exists(TRAINED_WEIGHTS_PATH):
        try:
            return EvalWeights.load(TRAINED_WEIGHTS_PATH).to_dict()
        except Exception:
            pass
    return EvalWeights(name="Default Trained Bot").to_dict()


@app.post("/api/weights/trained")
def save_trained_weights(req: WeightsUpdateRequest, request: Request):
    require_admin(request)
    try:
        weights = EvalWeights.from_dict(req.weights)
        weights.save(TRAINED_WEIGHTS_PATH)
        # Update in-memory trained bot
        if "trained" in bot_instances:
            bot_instances["trained"].update_weights(weights)
        return {"status": "success", "weights": weights.to_dict()}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to save weights: {e}")


@app.post("/api/game/review")
async def review_game(req: ReviewRequest):
    """
    Analyzes an entire played game move-by-move.
    Generates move classifications, accuracy scores, and eval history.
    Runs in a thread so it never blocks the FastAPI event loop.
    """
    if not req.moves:
        raise HTTPException(status_code=400, detail="No moves provided for review")

    # Validate moves list upfront – catch bad UCI before dispatching to thread
    import chess as _chess
    try:
        board_check = _chess.Board(req.initial_fen) if req.initial_fen else _chess.Board()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid initial FEN: {e}")
    for m in req.moves:
        try:
            mo = _chess.Move.from_uci(m)
            if mo not in board_check.legal_moves:
                raise HTTPException(
                    status_code=400,
                    detail=f"Illegal move '{m}' at ply {board_check.fullmove_number}. Send the game's UCI move list."
                )
            board_check.push(mo)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid UCI move string: '{m}'")

    # Cap depth: depth 2 is fast and accurate enough for coaching
    depth = min(3, max(1, req.depth))

    def _run():
        reviewer = GameReviewer(depth=depth)
        return reviewer.review_game(req.moves, req.initial_fen)

    try:
        report = await asyncio.to_thread(_run)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Analysis error: {exc}")

    return report


# ==================== HTTP & WEBSOCKET TRAINING LAB ====================

@app.post("/api/train/start")
def start_http_training(req: TrainStartRequest, request: Request):
    """Starts evolutionary self-play training in a background thread (HTTP fallback)."""
    require_admin(request)
    global _active_http_trainer
    generations = min(10, max(1, req.generations))
    depth = min(3, max(1, req.depth))
    base_personality = req.personality if req.personality in BOT_PERSONALITIES else "tal"
    base_weights = BOT_PERSONALITIES[base_personality]["weights"]

    with _training_lock:
        if _training_state["is_training"]:
            return {"status": "already_running", **_training_state}

        trainer = BotTrainer(output_path=TRAINED_WEIGHTS_PATH)
        _active_http_trainer = trainer
        _training_state.update({
            "is_training": True,
            "state": "running",
            "message": "AI Training Lab started! Optimizing gambit evaluation weights...",
            "progress": None,
            "weights": None,
            "error": None,
        })

    def _run_training():
        global _active_http_trainer
        try:
            def _on_progress(stats: Dict[str, Any]):
                with _training_lock:
                    _training_state["progress"] = stats
                    _training_state["message"] = (
                        f"Generation {stats['generation']}/{stats['total_generations']} "
                        f"(Best Score: {stats['best_score']})"
                    )

            best_weights = trainer.train_evolutionary(
                generations=generations,
                search_depth=depth,
                initial_weights=base_weights,
                progress_callback=_on_progress,
            )

            if "trained" in bot_instances:
                bot_instances["trained"].update_weights(best_weights)

            with _training_lock:
                was_stopped = _training_state["state"] == "stopped"
                _training_state["is_training"] = False
                _training_state["weights"] = best_weights.to_dict()
                if not was_stopped:
                    _training_state["state"] = "finished"
                    _training_state["message"] = "Training finished successfully!"
                _active_http_trainer = None
        except Exception as exc:
            with _training_lock:
                _training_state["is_training"] = False
                _training_state["state"] = "error"
                _training_state["error"] = str(exc)
                _training_state["message"] = f"Training error: {exc}"
                _active_http_trainer = None

    threading.Thread(target=_run_training, daemon=True).start()
    return {"status": "started", **_training_state}


@app.get("/api/train/status")
def get_http_training_status():
    """Returns current status of background training job."""
    with _training_lock:
        return dict(_training_state)


@app.post("/api/train/stop")
def stop_http_training(request: Request):
    """Stops active background training job."""
    require_admin(request)
    with _training_lock:
        if _active_http_trainer is not None:
            _active_http_trainer.stop_training()
        _training_state["is_training"] = False
        _training_state["state"] = "stopped"
        _training_state["message"] = "Training stopped by user."
        return dict(_training_state)


@app.websocket("/ws/train")
async def websocket_training(websocket: WebSocket):
    """
    Interactive real-time AI training channel:
    Streams generations, game results, weight evolutions, and board plies.
    """
    await websocket.accept()
    if ADMIN_TOKEN and websocket.query_params.get("admin_token") != ADMIN_TOKEN:
        await websocket.close(code=4403)
        return
    trainer = BotTrainer(output_path=TRAINED_WEIGHTS_PATH)

    try:
        while True:
            data = await websocket.receive_text()
            msg = json.loads(data)
            action = msg.get("action")

            if action == "start":
                generations = int(msg.get("generations", 3))
                depth = int(msg.get("depth", 2))
                base_personality = msg.get("personality", "tal")

                base_weights = BOT_PERSONALITIES.get(base_personality, BOT_PERSONALITIES["tal"])["weights"]

                await websocket.send_json({
                    "type": "started",
                    "generations": generations,
                    "depth": depth,
                    "message": "AI Training Lab started! Optimizing gambit evaluation weights..."
                })

                loop = asyncio.get_event_loop()

                def send_progress_sync(stats):
                    # Schedule coroutine in main loop
                    asyncio.run_coroutine_threadsafe(
                        websocket.send_json({"type": "progress", "data": stats}),
                        loop
                    )

                # Run training in background thread
                best_weights = await asyncio.to_thread(
                    trainer.train_evolutionary,
                    generations=generations,
                    search_depth=depth,
                    initial_weights=base_weights,
                    progress_callback=send_progress_sync
                )

                # Update in-memory trained bot instance
                if "trained" in bot_instances:
                    bot_instances["trained"].update_weights(best_weights)

                await websocket.send_json({
                    "type": "finished",
                    "message": "Training finished successfully!",
                    "weights": best_weights.to_dict()
                })

            elif action == "stop":
                trainer.stop_training()
                await websocket.send_json({"type": "stopped", "message": "Training stopped by user."})

    except WebSocketDisconnect:
        trainer.stop_training()
    except Exception as e:
        try:
            await websocket.send_json({"type": "error", "message": str(e)})
        except Exception:
            pass


# Static files mount
static_dir = os.path.join(os.path.dirname(__file__), "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

@app.get("/")
def serve_index():
    index_file = os.path.join(static_dir, "index.html")
    if os.path.exists(index_file):
        # Always revalidate HTML so version updates (badges, UI fixes) show up
        # immediately instead of the browser serving a stale cached page.
        return FileResponse(index_file, headers={
            "Cache-Control": "no-cache, must-revalidate",
        })
    return JSONResponse({"message": "Chess Server Running. Static UI not found."})


@app.get("/sw.js")
def service_worker():
    """v1.22: PWA service worker — served at the ROOT so its scope covers the
    whole site (caching navigations for full offline play)."""
    sw_file = os.path.join(static_dir, "sw.js")
    if os.path.exists(sw_file):
        return FileResponse(sw_file, media_type="application/javascript", headers={
            "Cache-Control": "no-cache",
            "Service-Worker-Allowed": "/",
        })
    return JSONResponse({"message": "service worker not found"}, status_code=404)
