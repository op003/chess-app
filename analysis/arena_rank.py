#!/usr/bin/env python3
"""Bot ranking arena — round-robin to find the strongest bot after Stockfish 17.
Blitz-realistic settings: gambit/Carlsen books on, short think times."""
import time, sys, chess
from app.engine.bot import ChessBot

GAMES_LOG = []
CFG = {
    # id: (factory, make-move lambda)
    "morphy":   lambda b, h: BOT_MORPHY.choose_move(b, depth=2, max_time=0.35, move_history=h),
    "kasparov": lambda b, h: BOT_KASPAROV.choose_move(b, depth=2, max_time=0.35, move_history=h),
    "carlsen":  lambda b, h: BOT_CARLSEN.choose_move(b, depth=2, max_time=0.35, move_history=h),
    "trained":  lambda b, h: BOT_TRAINED.choose_move(b, depth=2, max_time=0.35, move_history=h),
    "maia2600": lambda b, h: BOT_MAIA.choose_move(b, depth=1, max_time=1.0, move_history=h, maia_elo=2600.0),
    "sf1800":   lambda b, h: BOT_SF.choose_move(b, depth=1, max_time=2.0, move_history=h, sf_elo=1800),
}
NAMES = {"morphy": "Morphy", "kasparov": "Kasparov", "carlsen": "Carlsen",
         "trained": "CustomTrained", "maia2600": "Maia-3@2600", "sf1800": "SF17@1800(หมุด)"}
IDS = ["morphy", "kasparov", "carlsen", "trained", "maia2600", "sf1800"]

BOT_MORPHY = ChessBot("morphy")
BOT_KASPAROV = ChessBot("kasparov")
BOT_CARLSEN = ChessBot("carlsen")
BOT_TRAINED = ChessBot("trained")
BOT_MAIA = ChessBot("maia3")
BOT_SF = ChessBot("stockfish")

def sf_eval_cp(board, movetime=0.15):
    import chess.engine
    lim = chess.engine.Limit(time=movetime, depth=8)
    info = SF_ENG.analyse(board, lim, info=chess.engine.INFO_SCORE)
    s = info["score"].pov(chess.WHITE)
    return s.score(mate_score=10000)

import chess.engine
SF_ENG = chess.engine.SimpleEngine.popen_uci(["app/engine/bin/stockfish17"])
SF_ENG.configure({"Threads": 1, "Hash": 64})

def adjudicate(board):
    cp = sf_eval_cp(board)
    if abs(cp) >= 250:
        return "1-0" if cp > 0 else "0-1", f"adj(cp={cp})"
    return "1/2-1/2", f"adj-draw(cp={cp})"

def play_game(wid, bid, max_plies=140):
    board = chess.Board()
    hist = []
    while True:
        out = board.outcome(claim_draw=False)
        if out:
            return (out.result() or "*"), "natural"
        if len(hist) >= max_plies:
            return adjudicate(board)
        sid = wid if board.turn == chess.WHITE else bid
        mv, info = CFG[sid](board, hist)
        if mv is None:
            return ("0-1" if board.turn == chess.WHITE else "1-0"), "no-move"
        board.push(mv); hist.append(mv.uci())

def play_game_timed(wid, bid, max_plies=100):
    board = chess.Board()
    hist = []
    tsum = {wid: 0.0, bid: 0.0}
    nmoves = {wid: 0, bid: 0}
    while True:
        out = board.outcome(claim_draw=False)
        if out:
            return out.result(), "natural", tsum, nmoves, board
        if len(hist) >= max_plies:
            res, how = adjudicate(board)
            return res, how, tsum, nmoves, board
        sid = wid if board.turn == chess.WHITE else bid
        t0 = time.time()
        mv, info = CFG[sid](board, hist)
        tsum[sid] += time.time() - t0
        nmoves[sid] += 1
        if mv is None:
            return ("0-1" if board.turn == chess.WHITE else "1-0"), "no-move", tsum, nmoves, board
        board.push(mv)
        hist.append(mv.uci())

pts = {i: 0.0 for i in IDS}
tstat = {i: [0.0, 0] for i in IDS}
details = []
pairings = [(a, b) for x, a in enumerate(IDS) for b in IDS[x+1:]]
for gi, (a, b) in enumerate(pairings):
    wid, bid = (a, b) if (gi % 2 == 0) else (b, a)
    print(f"[{gi+1}/15] start {NAMES[wid]}(W) vs {NAMES[bid]}(B) ...", flush=True)
    res, how, tsum, nmoves, _ = play_game_timed(wid, bid)
    for sid in (wid, bid):
        tstat[sid][0] += tsum[sid]; tstat[sid][1] += nmoves[sid]
    if res == "1-0":   pts[wid] += 1.0
    elif res == "0-1": pts[bid] += 1.0
    else:              pts[wid] += 0.5; pts[bid] += 0.5
    line = f"[{gi+1}/15] {NAMES[wid]}(W) vs {NAMES[bid]}(B) = {res} ({how})"
    print(line, flush=True); details.append(line)
SF_ENG.quit()

print("\n===== RANKING (blitz settings: book on, depth2/0.6s, Maia@2600, SF@1800 anchor) =====")
for rank, sid in enumerate(sorted(IDS, key=lambda i: -pts[i]), 1):
    avg = tstat[sid][0] / max(1, tstat[sid][1])
    print(f"#{rank} {NAMES[sid]:<16} {pts[sid]:>5.1f}/15   avg {avg*1000:>5.0f} ms/move")
