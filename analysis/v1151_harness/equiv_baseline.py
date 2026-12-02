#!/usr/bin/env python3
"""Baseline equivalence data: exact search results (no time cap) + evaluate() values.
Run BEFORE optimizations; after patching, equiv_check must reproduce this byte-for-byte."""
import json, chess, time
from app.engine.search import SearchEngine
from app.engine.evaluator import Evaluator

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
DEPTHS = [2, 3, 4]

ev = Evaluator()
se = SearchEngine(ev)
out = {"search": {}, "eval": {}}
t0 = time.time()
for name, fen in POSITIONS.items():
    b = chess.Board(fen)
    out["eval"][name] = ev.evaluate(b)
    for d in DEPTHS:
        se.clear()
        mv, score, stats = se.find_best_move(b, depth=d, max_time=600.0)
        out["search"][f"{name}_d{d}"] = {"move": mv.uci() if mv else None, "score": score, "nodes": stats.get("nodes")}
        print(f"{name} d{d}: move={mv} score={score} nodes={stats.get('nodes')}", flush=True)
print(f"total {time.time()-t0:.1f}s")
json.dump(out, open("equiv_baseline.json", "w"), indent=1, sort_keys=True)
print("WROTE equiv_baseline.json")
