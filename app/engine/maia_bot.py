"""
Maia-3 ONNX bot — human-like, Elo-conditioned neural network (v1.10).

Model: maia3-23m.fp16.onnx (models_maia/), trained by the Maia Chess team
(CSSLab / maia-chess) on millions of human games. Conditions its move
distribution on BOTH players' Elo, so it plays like a typical 700-1000
human when dialed there — perfect practice partner for chess.com goals.

I/O contract (validated against outusuke/maia3-tauri Rust reference):
  inputs : tokens   float32 [batch, 64, 12]  (one-hot piece per square,
                     side-to-move perspective: rank-flip sq^56 + color swap
                     when black; piece_num P=1..K=6, black +6)
           elo_self float32 [batch]
           elo_oppo float32 [batch]
  outputs: logits_move  float32 [batch, 4352]
                     (base = from*64+to with black rank-mirror;
                      promotions = 4096 + (file_from*8+file_to)*4 + {q,r,b,n},
                      encoded white-style a7a8, mirrored for black)
           logits_value float32 [batch, 3]  = [loss, draw, win] logits

NOTE (sandbox/CPU): onnxruntime must run with graph optimizations DISABLED
and 1-2 intra-op threads, otherwise fp16 kernels can segfault (oneDNN).
"""
import os
import threading
from typing import Any, Dict, List, Optional, Tuple

import chess
import numpy as np

MODEL_PATH = os.path.abspath(os.path.join(
    os.path.dirname(__file__), '..', '..', 'models_maia', 'maia3-23m.fp16.onnx'))

ELO_MIN, ELO_MAX, ELO_DEFAULT = 500.0, 2600.0, 1000.0

_PIECE_NUM = {
    chess.PAWN: 1, chess.KNIGHT: 2, chess.BISHOP: 3,
    chess.ROOK: 4, chess.QUEEN: 5, chess.KING: 6,
}
_PROMO_NUM = {'q': 0, 'r': 1, 'b': 2, 'n': 3}
N_BASE_MOVES = 4096

_session = None
_session_lock = threading.Lock()


def available() -> bool:
    """True when onnxruntime + the model file are usable on this host."""
    try:
        import onnxruntime  # noqa: F401
    except Exception:
        return False
    return os.path.exists(MODEL_PATH)


def _get_session():
    global _session
    with _session_lock:
        if _session is None:
            import onnxruntime as ort
            so = ort.SessionOptions()
            so.graph_optimization_level = ort.GraphOptimizationLevel.ORT_DISABLE_ALL
            so.intra_op_num_threads = 2
            _session = ort.InferenceSession(
                MODEL_PATH, so, providers=['CPUExecutionProvider'])
        return _session


def clamp_elo(elo: Optional[float]) -> float:
    try:
        elo = float(elo)
    except (TypeError, ValueError):
        return ELO_DEFAULT
    return max(ELO_MIN, min(ELO_MAX, elo))


def _tokenize_board(board: chess.Board) -> np.ndarray:
    t = np.zeros(64 * 12, dtype=np.float32)
    flip = board.turn == chess.BLACK
    for sq in chess.SQUARES:
        piece = board.piece_at(sq)
        if piece is None:
            continue
        idx = (sq ^ 56) if flip else sq
        # v1.19 fix: in the mirrored (black-to-move) view the squares are flipped,
        # so piece colors must ALSO swap — black pieces become "white" tokens and
        # vice versa, exactly like chess.Board.mirror(). The old condition was a
        # no-op (both branches tested piece.color == chess.BLACK), which encoded
        # black pieces as black tokens on white squares -> a position the model
        # never saw -> near-uniform logits -> Maia played ~random as Black.
        color_swapped = (piece.color == chess.WHITE) if flip else (piece.color == chess.BLACK)
        token = _PIECE_NUM[piece.piece_type] + (6 if color_swapped else 0)
        t[idx * 12 + token - 1] = 1.0
    return t


def _move_index(uci: str, black: bool) -> Optional[int]:
    """Vocabulary index for a UCI move (mirrored for the black side)."""
    if len(uci) == 5:
        promo = _PROMO_NUM.get(uci[4])
        if promo is None:
            return None
        if black:
            if uci[1] != '2' or uci[3] != '1':
                return None
        else:
            if uci[1] != '7' or uci[3] != '8':
                return None
        return N_BASE_MOVES + (ord(uci[0]) - 97) * 32 + (ord(uci[2]) - 97) * 4 + promo
    if len(uci) != 4:
        return None
    try:
        frm = (int(uci[1]) - 1) * 8 + (ord(uci[0]) - 97)
        to = (int(uci[3]) - 1) * 8 + (ord(uci[2]) - 97)
    except (ValueError, IndexError):
        return None
    if black:
        frm ^= 56
        to ^= 56
    return frm * 64 + to


def predict(board: chess.Board, elo_self: float = ELO_DEFAULT,
            elo_oppo: float = ELO_DEFAULT) -> Tuple[np.ndarray, np.ndarray]:
    """Returns (logits_move[4352], wdl[3]) for the position."""
    sess = _get_session()
    tokens = _tokenize_board(board).reshape(1, 64, 12)
    lm, lv = sess.run(None, {
        'tokens': tokens,
        'elo_self': np.array([float(elo_self)], dtype=np.float32),
        'elo_oppo': np.array([float(elo_oppo)], dtype=np.float32),
    })
    v = lv[0].astype(np.float64)
    wdl = np.exp(v - v.max())
    wdl /= wdl.sum()
    return lm[0], wdl


def choose_maia_move(
    board: chess.Board,
    elo: float = ELO_DEFAULT,
    temperature: float = 1.0,
) -> Tuple[Optional[chess.Move], Dict[str, Any]]:
    """
    Picks a move by sampling the human move distribution softmax(logits/T)
    restricted to legal moves — i.e. plays like a typical player of the
    given Elo (temperature 1.0 = the model's authentic distribution).
    """
    elo = clamp_elo(elo)
    t0 = __import__('time').time()
    logits, wdl = predict(board, elo, elo)
    black = board.turn == chess.BLACK

    scored: List[Tuple[int, float, chess.Move]] = []
    for mv in board.legal_moves:
        idx = _move_index(mv.uci(), black)
        if idx is not None:
            scored.append((idx, float(logits[idx]), mv))
    if not scored:
        return None, {"engine": "maia3", "error": "no vocab coverage"}

    arr = np.array([s[1] for s in scored], dtype=np.float64)
    arr_t = arr / max(1e-6, temperature)
    arr_t -= arr_t.max()
    probs = np.exp(arr_t)
    probs /= probs.sum()
    pick = int(np.random.default_rng().choice(len(scored), p=probs))
    idx, logit, move = scored[pick]

    ordered = sorted(scored, key=lambda s: -s[1])
    top_uci = [(s[2].uci(), round(s[1], 3)) for s in ordered[:3]]

    elapsed = __import__('time').time() - t0
    info: Dict[str, Any] = {
        "is_book": False,
        "engine": "maia3-onnx",
        "maia_elo": int(elo),
        "wdl": [round(float(x), 3) for x in wdl],
        "eval_cp": int(round(float((wdl[2] - wdl[0]) * 300))),
        "nodes": 1,
        "depth": 0,
        "time": round(elapsed, 3),
        "comment": (
            f"Maia-3 (Elo {int(elo)}): 'I play like the humans I learned from — "
            f"win chance now {float(wdl[2]):.0%}.'"
        ),
        "top": top_uci,
    }
    return move, info


def top_human_lines(board: chess.Board, elo: float = ELO_DEFAULT, lines: int = 3) -> Dict[str, Any]:
    """v1.23: top-N most-human candidate moves (Maia move distribution).

    One "line" per move — Maia has no search, so each line carries the model's
    probability share (sums to 1 over the returned moves) instead of an engine
    eval, plus the position's overall WDL eval (white POV, app convention).
    """
    import numpy as np
    if not available():
        return {"lines": [], "engine": "maia3", "error": "onnx unavailable"}
    try:
        lines = max(1, min(5, int(lines)))
    except (TypeError, ValueError):
        lines = 3
    elo = clamp_elo(elo)
    logits, wdl = predict(board, elo, elo)
    black = board.turn == chess.BLACK
    scored = []
    for mv in board.legal_moves:
        idx = _move_index(mv.uci(), black)
        if idx is not None:
            scored.append((float(logits[idx]), mv))
    if not scored:
        return {"lines": [], "engine": "maia3", "error": "no vocab coverage"}
    scored.sort(key=lambda t: -t[0])
    top = scored[:lines]
    arr = np.array([s[0] for s in top], dtype=np.float64)
    arr -= arr.max()
    probs = np.exp(arr)
    probs /= probs.sum()
    san_board = board.copy(stack=False)
    out = []
    for (logit, mv), p in zip(top, probs):
        out.append({
            "multipv": len(out) + 1,
            "uci": mv.uci(),
            "san": san_board.san(mv),
            "share": round(float(p), 3),
            "logit": round(logit, 3),
        })
    return {
        "lines": out,
        "engine": "maia3",
        "eval_cp": int(round(float((wdl[2] - wdl[0]) * 300))),
        "elo": int(elo),
    }
