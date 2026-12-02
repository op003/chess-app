#!/usr/bin/env python3
"""v1.15.1 perf baseline: how deep does the search get in 1.5s (server cap)? + cProfile hotspots."""
import sys, time, cProfile, pstats, io, chess
from app.engine.search import SearchEngine
from app.engine.evaluator import Evaluator
from app.engine.bot import ChessBot

POSITIONS = {
    "ft8_critical": "r4r2/pp1k2pp/2p1q3/2N4n/8/4PP2/P1PNK1PP/1R5R b - - 1 19",
    "middlegame":   "r4rk1/pp1k2pp/2p1q3/2N4n/8/4PP2/P1PNK1PP/1R2R2K b - - 1 25",
    "kp_endgame":   "8/8/8/4k3/8/8/4P3/4K3 w - - 0 1",
}

ev = Evaluator()
se = SearchEngine(ev)

print("=== BASELINE: find_best_move(depth=6, max_time=1.5) ===")
for name, fen in POSITIONS.items():
    b = chess.Board(fen)
    t0 = time.time()
    mv, score, stats = se.find_best_move(b, depth=6, max_time=1.5)
    dt = time.time() - t0
    print(f"{name:<14} depth_reached={stats['depth']} nodes={stats['nodes']:>8} nps={stats['nps']:>8} wall={dt:.2f}s move={b.san(mv)}", flush=True)

print("\n=== cProfile: middlegame d5 (no time cap, full run) ===")
b = chess.Board(POSITIONS["middlegame"])
pr = cProfile.Profile()
pr.enable()
se.clear()
se.find_best_move(b, depth=5, max_time=60.0)
pr.disable()
s = io.StringIO()
ps = pstats.Stats(pr, stream=s).sort_stats("cumulative")
ps.print_stats(18)
print("\n".join(s.getvalue().splitlines()[:30]))
