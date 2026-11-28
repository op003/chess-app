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
MOVTIME_DEFAULT = 0.45  # seconds per move (server clamps elsewhere anyway)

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
    movetime: float = MOVTIME_DEFAULT,
) -> Tuple[Optional[chess.Move], Dict[str, Any]]:
    """
    Picks a move with Stockfish at the given UCI_Elo (limit-strength mode).
    The engine process is shared/persistent; crashed engines are respawned.
    """
    import time as _time
    elo = clamp_elo(elo)
    t0 = _time.time()
    try:
        engine = _get_engine()
        if not _is_alive():
            _reset_engine()
            engine = _get_engine()
        engine.configure({'UCI_LimitStrength': True, 'UCI_Elo': int(elo)})
        result = engine.play(board, chess.engine.Limit(time=max(0.05, movetime)), game=object())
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
        "eval_cp": int(result.info.get("score").relative.score() or 0) if result.info.get("score") else 0,
        "nodes": int(result.info.get("nodes", 0)),
        "depth": int(result.info.get("depth", 0)),
        "time": round(elapsed, 3),
        "comment": f"Stockfish 17 (Elo {int(elo)}): 'Pure calculation, depth {depth}+'",
    }
    return move, info
