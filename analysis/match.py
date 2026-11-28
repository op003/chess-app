"""Maia-3 (policy argmax, Elo-conditioned) vs our website bots."""
import sys, time
sys.path.insert(0, '/home/user/chess-app')
sys.path.insert(0, '/tmp/maia')
import numpy as np, chess
from maia3_lib import make_session, predict
from app.engine.bot import ChessBot
from app.engine.evaluator import Evaluator, EvalWeights

sess = make_session('/tmp/chessarrow/maia3-23m.fp16.onnx')

def maia_move(board, elo):
    sc, wdl = predict(sess, board, elo, elo)
    return sc[0][1] if sc else None, wdl

anchor = Evaluator(EvalWeights())
def adjudicate(board):
    white = anchor.evaluate(board)
    side = white if board.turn == chess.WHITE else -white
    return 1.0 if side >= 150 else (0.0 if side <= -150 else 0.5)

def play(maia_elo, opp_bot, maia_white):
    board = chess.Board()
    while not board.is_game_over(claim_draw=False):
        if (board.turn == chess.WHITE) == maia_white:
            mv, _ = maia_move(board, maia_elo)
        else:
            mv, _ = opp_bot.choose_move(board, depth=2, max_time=0.35)
        board.push(mv)
        if board.ply() >= 80:
            return adjudicate(board)
    r = board.result(claim_draw=False)
    maia_score = {'1-0': 1.0, '0-1': 0.0, '1/2-1/2': 0.5}[r]
    return maia_score if maia_white else 1.0 - maia_score

def run(label, elo, opp_bot, games=8):
    pts = 0.0
    t0 = time.time()
    for i in range(games):
        mw = (i % 2 == 0)
        s = play(elo, opp_bot, mw)
        pts += s
    print(f"{label:<28} {pts:.1f}/{games} ({100*pts/games:.0f}%)  [{time.time()-t0:.0f}s]", flush=True)
    return pts, games

tp = tg = 0.0
ng = 0
trained_bot = ChessBot('trained', custom_weights=EvalWeights.load('weights/trained_trained.json'))
for elo in (1100, 1500, 1900, 2200):
    p, g = run(f"maia3-23m elo{elo} vs trained", elo, trained_bot, 8)
    tp += p; tg += g
print(f"TOTAL maia vs trained: {tp:.1f}/{tg} = {100*tp/tg:.1f}%")
for pid in ('kasparov', 'morphy'):
    opp = ChessBot(pid, custom_weights=EvalWeights.load(f'weights/trained_{pid}.json'))
    run(f"maia3-23m elo1900 vs {pid}", 1900, opp, 8)
