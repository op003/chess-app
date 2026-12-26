"""
Stockfish 17 UCI bot (v1.11) — the real engine, strength-dialable.

Runs the GPL'd Stockfish 17 binary (app/engine/bin/stockfish17) as a separate
subprocess via the UCI protocol (python-chess engine API). Per GPL, the binary
is conveyed as an independent program; see bin/STOCKFISH_LICENSE.txt.

Strength: UCI_LimitStrength + UCI_Elo (1320-2850 clamped here; SF's own range
is 1320-3190 but anything past ~2850 exceeds the Skill-Level ceiling).
Calibration (sandbox, 24 games vs our champion at 0.35s/move both):
  SF elo1320 ~ 50%, elo1500 ~ 42%, elo1800 ~ 58%, elo2100 ~ 58%
  -> our champion sits between SF elo 1400-1600.
"""
import os
import threading
from typing import Any, Dict, Optional, Tuple

import chess

SF_PATH = os.path.abspath(os.path.join(
    os.path.dirname(__file__), 'bin', 'stockfish17'))

ELO_MIN, ELO_MAX, ELO_DEFAULT = 1320, 2850, 2000
MOVTIME_FLOOR = 0.45    # seconds per move at the bottom of the dial
MOVTIME_CEIL = 3.5      # seconds per move at the top of the dial
# v1.14.2: FT#5 post-mortem — "SF Elo 2820" was cosmetic: UCI_LimitStrength
# only perturbs move choice; with a 0.45 s hard think time the real strength
# was far below the label and got out-thought by chess.com's true-2820 engine
# (Qd8# at move 41). Think time now scales with the Elo dial; at >=2800
# LimitStrength is disabled entirely (real full-strength Stockfish 17).
FULL_STRENGTH_ELO = 2800
# Depth dial (1-5) also sets a floor on think time — it is now HONEST for SF.
DEPTH_MOVTIME = {1: 0.15, 2: 0.45, 3: 1.2, 4: 2.2, 5: 3.5}

_engine = None
_engine_lock = threading.Lock()


def available() -> bool:
    try:
        import chess.engine  # noqa: F401
    except Exception:
        return False
    return os.path.exists(SF_PATH) and os.access(SF_PATH, os.X_OK)


def clamp_elo(elo: Optional[float]) -> float:
    try:
        elo = float(elo)
    except (TypeError, ValueError):
        return float(ELO_DEFAULT)
    return max(ELO_MIN, min(ELO_MAX, elo))


def movetime_for(elo: Optional[float], depth: Optional[int] = None) -> float:
    """Think time for the SF dial (v1.14.2): scales linearly 0.45s->3.5s over
    the Elo range; the depth slider acts as a floor. Pure + testable."""
    e = clamp_elo(elo)
    ratio = (e - ELO_MIN) / (ELO_MAX - ELO_MIN)
    mt = MOVTIME_FLOOR + ratio * (MOVTIME_CEIL - MOVTIME_FLOOR)
    if depth is not None:
        try:
            mt = max(mt, DEPTH_MOVTIME.get(int(max(1, min(5, depth))), MOVTIME_FLOOR))
        except (TypeError, ValueError):
            pass
    return max(MOVTIME_FLOOR, min(MOVTIME_CEIL, mt))


def _get_engine():
    """Lazily spawns and keeps ONE persistent UCI engine process."""
    global _engine
    with _engine_lock:
        if _engine is None:
            import chess.engine
            _engine = chess.engine.SimpleEngine.popen_uci(SF_PATH)
            _engine.configure({'Threads': 1, 'Hash': 16})
        return _engine


def _is_alive() -> bool:
    try:
        _get_engine().ping()
        return True
    except Exception:
        return False


def _reset_engine() -> None:
    global _engine
    with _engine_lock:
        try:
            if _engine is not None:
                _engine.quit()
        except Exception:
            pass
        _engine = None


def choose_sf_move(
    board: chess.Board,
    elo: float = ELO_DEFAULT,
    movetime: Optional[float] = None,
    depth: Optional[int] = None,
) -> Tuple[Optional[chess.Move], Dict[str, Any]]:
    """
    Picks a move with Stockfish. Think time scales with the Elo dial
    (movetime_for); at elo >= 2800 the engine runs at FULL strength.
    The engine process is shared/persistent; crashed engines are respawned.
    """
    import time as _time
    elo = clamp_elo(elo)
    if movetime is None:
        movetime = movetime_for(elo, depth)
    full_strength = elo >= FULL_STRENGTH_ELO
    t0 = _time.time()
    try:
        engine = _get_engine()
        if not _is_alive():
            _reset_engine()
            engine = _get_engine()
        if full_strength:
            engine.configure({'UCI_LimitStrength': False})
        else:
            engine.configure({'UCI_LimitStrength': True, 'UCI_Elo': int(elo)})
        # info=INFO_ALL is REQUIRED — without it python-chess discards depth/score
        # (v1.14.2: this made eval_cp report 0 for every SF move).
        result = engine.play(
            board, chess.engine.Limit(time=max(0.05, movetime)), game=object(),
            info=chess.engine.INFO_ALL,)
        move = result.move
        if move is None or move not in board.legal_moves:
            raise RuntimeError(f"illegal/missing move: {move}")
    except Exception as exc:  # engine crash / spawn failure
        _reset_engine()
        return None, {"engine": "stockfish", "error": str(exc)[:180]}

    elapsed = _time.time() - t0
    depth = int(result.info.get("depth", 0)) or 12
    info: Dict[str, Any] = {
        "is_book": False,
        "engine": "stockfish17",
        "sf_elo": int(elo),
        "sf_full": full_strength,
        "eval_cp": int(result.info.get("score").relative.score() or 0) if result.info.get("score") else 0,
        "nodes": int(result.info.get("nodes", 0)),
        "depth": int(result.info.get("depth", 0)),
        "time": round(elapsed, 3),
        "comment": (f"Stockfish 17 FULL STRENGTH: 'Pure calculation, depth {depth}+'")
        if full_strength else (f"Stockfish 17 (Elo {int(elo)}, {round(movetime, 2)}s/move): 'Pure calculation, depth {depth}+'"),
    }
    return move, info


def analyze_lines(
    board: chess.Board,
    elo: float = ELO_DEFAULT,
    lines: int = 3,
    movetime: Optional[float] = None,
) -> Dict[str, Any]:
    """v1.23: Multi-PV analysis — the top-N Stockfish lines with SAN + white-POV eval.

    Uses the shared persistent engine with UCI_MultiPV (restored to 1 right
    after, before any other caller touches the engine). Eval convention matches
    choose_sf_move/the app: white-POV centipawns (mate bounded to ±100000).
    Returns {"lines": [{multipv, uci, san, line_san, eval_cp, depth}], "engine", "time"}.
    """
    import time as _time
    try:
        lines = max(1, min(5, int(lines)))
    except (TypeError, ValueError):
        lines = 3
    elo = clamp_elo(elo)
    if movetime is None:
        movetime = movetime_for(elo)
    t0 = _time.time()
    try:
        engine = _get_engine()
        if not _is_alive():
            _reset_engine()
            engine = _get_engine()
        engine.configure({
            'UCI_LimitStrength': False, 'Threads': 1, 'Hash': 16,
        })
        # NOTE: the option is "MultiPV" in SF17 (not UCI_MultiPV). python-chess
        # sets/restores per-call options itself via the multipv kwarg.
        results = list(engine.analysis(
            board, chess.engine.Limit(time=max(0.2, movetime)),
            game=object(), info=chess.engine.INFO_ALL, multipv=lines,
        ))

        # Group the streaming infos by line id; keep the deepest info per line.
        best: Dict[int, Any] = {}
        for r in results:
            mpv = r.get("multipv")
            if not mpv or not r.get("pv"):
                continue
            prev = best.get(mpv)
            if prev is None or (r.get("depth") or 0) >= (prev.get("depth") or 0):
                best[mpv] = r

        out_lines = []
        for mpv in sorted(best):
            r = best[mpv]
            pv = r["pv"]
            san_board = board.copy(stack=False)
            line_san = []
            for mv in pv:
                if mv not in san_board.legal_moves:
                    break
                line_san.append(san_board.san(mv))
                san_board.push(mv)
            if not line_san:
                continue
            score = r.get("score")
            cp = None
            if score is not None:
                try:
                    cp = int(score.white().score(mate_score=100000) or 0)
                except Exception:
                    cp = None
            out_lines.append({
                "multipv": mpv,
                "uci": pv[0].uci(),
                "san": line_san[0],
                "line_san": line_san[:12],
                "eval_cp": cp,
                "depth": int(r.get("depth") or 0),
            })
        return {"lines": out_lines, "engine": "stockfish17",
                "time": round(_time.time() - t0, 3)}
    except Exception as exc:  # engine crash / spawn failure
        _reset_engine()
        return {"lines": [], "engine": "stockfish17", "error": str(exc)[:180]}
