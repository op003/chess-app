import json, chess, time
from app.engine.search import SearchEngine
from app.engine.evaluator import Evaluator

base = json.load(open("analysis/v1151_harness/equiv_baseline.json"))
POSITIONS = {
    "start": chess.STARTING_FEN,
    "sicilian": "rnbqkbnr/pp1ppppp/8/2p5/4P3/8/PPPP1PPP/RNBQKBNR w - - 0 2",
    "ft8_critical": "r4r2/pp1k2pp/2p1q3/2N4n/8/4PP2/P1PNK1PP/1R5R b - - 1 19",
    "middlegame": "r4rk1/pp1k2pp/2p1q3/2N4n/8/4PP2/P1PNK1PP/1R2R2K b - - 1 25",
    "kp_endgame": "8/8/8/4k3/8/8/4P3/4K3 w - - 0 1",
    "tactics": "r1bqkb1r/pppp1ppp/2n2n2/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w - - 4 4",
    "pawn_race": "8/P7/8/8/8/8/p6p/K6k w - - 0 1",
    "in_check": "rnb1kbnr/pppp1ppp/8/4p3/6Pq/5P2/PPPPP2P/RNBQKBNR w KQkq - 1 3",
}
ev = Evaluator(); se = SearchEngine(ev)
ok = True; t0 = time.time()
for name, fen in POSITIONS.items():
    b = chess.Board(fen)
    ev_val = ev.evaluate(b)
    if ev_val != base["eval"][name]:
        ok = False; print(f"EVAL MISMATCH {name}: {ev_val} != {base['eval'][name]}")
    for d in [2, 3, 4]:
        se.clear()
        mv, score, stats = se.find_best_move(b, depth=d, max_time=600.0)
        got = {"move": mv.uci() if mv else None, "score": score, "nodes": stats.get("nodes")}
        want = base["search"][f"{name}_d{d}"]
        if got != want:
            ok = False; print(f"SEARCH MISMATCH {name} d{d}: {got} != {want}")
print(("EQUIVALENT_OK — all searches + evals identical to baseline" if ok else "MISMATCH_FOUND") + f" ({time.time()-t0:.1f}s)")
