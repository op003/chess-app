"""Bobby Fischer bot — server-side wrapper around the vendored FischerBot.

Upstream: github.com/zoniin/FischerBot (MIT, (c) 2025 FischerBot), vendored at
app/engine/fischerbot/ with its data in app/engine/fischerbot_data/ (book.json
built from 731 real Fischer games, style model, and the source PGN corpus).

Policy (upstream's own): 1) openings he actually played (weighted, cited to the
real game), 2) its own PVS engine, 3) a style model may pick a more
"Fischer-like" move only when a verification search proves it costs less than
its margin — style never overrides tactics.

Era dial = the "Four Fischers": the opening book is limited to the games he
had played by that year, matching how strong he was then.
"""
import threading
from typing import Any, Dict, Optional, Tuple

import chess

# Budgets fit the API's 1.5s cap (upstream budgets were 1.5-4.0s on serverless).
ERAS: Dict[str, Dict[str, Any]] = {
    "prodigy":    {"time_budget_ms": 1100, "max_depth": 4,  "style_margin_cp": 60, "book_year": 1956},
    "grandmaster": {"time_budget_ms": 1200, "max_depth": 7,  "style_margin_cp": 50, "book_year": 1958},
    "champion":   {"time_budget_ms": 1300, "max_depth": 64, "style_margin_cp": 40, "book_year": 1963},
    "world":      {"time_budget_ms": 1300, "max_depth": 64, "style_margin_cp": 30, "book_year": 1972, "book_later": True},
}
DEFAULT_ERA = "world"
ERA_LABELS = {
    "prodigy": "Bobby, age 13 (1956, ~2100)",
    "grandmaster": "Grandmaster at 15 (1958, ~2400)",
    "champion": "U.S. Champion 11-0 (1963, ~2650)",
    "world": "World Champion (1972, ~2800)",
}

_instances: Dict[str, Any] = {}
_locks: Dict[str, threading.Lock] = {}
_guard = threading.Lock()


def fischer_available() -> bool:
    try:
        from .fischerbot.bot import FischerBot  # noqa: F401
        return True
    except Exception:
        return False


def _get_bot(era: str):
    from .fischerbot.bot import FischerBot
    with _guard:
        bot = _instances.get(era)
        if bot is None:
            bot = FischerBot(**ERAS[era])
            _instances[era] = bot
            _locks.setdefault(era, threading.Lock())
        return bot, _locks[era]


def choose_fischer_move(board: chess.Board, era: Optional[str] = None) -> Tuple[Optional[chess.Move], Dict[str, Any]]:
    """Pick a move like Fischer. Returns (move, info) in the app's stats format.

    info['comment'] carries the real-game citation for book moves.
    info['eval_cp'] is white-POV (the app's convention).
    """
    era = era if era in ERAS else DEFAULT_ERA
    from .fischerbot.bot import FischerBot  # noqa: F401
    bot, lock = _get_bot(era)
    with lock:
        choice = bot.choose(board)

    if choice is None or choice.move is None:
        return None, {}
    mover_white = board.turn == chess.WHITE
    eval_white = None
    if choice.eval_cp is not None:
        eval_white = choice.eval_cp if mover_white else -choice.eval_cp

    info: Dict[str, Any] = {
        "source": choice.source,
        "depth": choice.depth,
        "nodes": choice.nodes,
        "time": (choice.time_ms or 0) / 1000.0,
        "eval_cp": eval_white,
        "is_book": choice.source == "book",
        "gambit_name": choice.book_citation,
        "fischer_era": era,
    }
    p_name = "Bobby"
    if choice.source == "book" and choice.book_citation:
        info["comment"] = f"{p_name}: 'This is from my own games — {choice.book_citation}.'"
    elif choice.source == "search+style":
        eng = f" (engine preferred {choice.engine_san})" if choice.engine_san else ""
        info["comment"] = f"{p_name}: 'The best move is not always the most honest one.'{eng}"
    else:
        info["comment"] = f"{p_name}: 'I don't believe in psychology. I believe in good moves.'"
    return choice.move, info
