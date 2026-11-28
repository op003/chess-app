import sys, time
sys.path.insert(0, '/home/user/chess-app')
import chess, os
from app.engine.bot import ChessBot
from app.engine.evaluator import Evaluator, EvalWeights

carlsen = ChessBot('carlsen', custom_weights=EvalWeights.load('weights/trained_carlsen.json'))
opponents = {}
for pid in ('trained', 'kasparov', 'morphy'):
    wpath = f'weights/trained_{pid}.json'
    w = EvalWeights.load(wpath) if os.path.exists(wpath) else None
    opponents[pid] = ChessBot(pid, custom_weights=w)
    print(f'loaded {pid}: {"trained" if w else "preset"} weights')
anchor_eval = Evaluator(EvalWeights())

def adjudicate(board):
    white = anchor_eval.evaluate(board)
    side = white if board.turn == chess.WHITE else -white
    return 1.0 if side >= 150 else (0.0 if side <= -150 else 0.5)

def play(white_bot, black_bot):
    board = chess.Board()
    while not board.is_game_over(claim_draw=False):
        bot = white_bot if board.turn == chess.WHITE else black_bot
        mv, _ = bot.choose_move(board, depth=2, max_time=0.35)
        board.push(mv)
        if board.ply() >= 80:
            return adjudicate(board)
    r = board.result(claim_draw=False)
    return {'1-0': 1.0, '0-1': 0.0, '1/2-1/2': 0.5}.get(r, 0.5)

total_pts = total_g = 0
for pid, opp in opponents.items():
    pts = g = 0
    t0 = time.time()
    for i in range(6):
        if i % 2 == 0:
            s = play(carlsen, opp)
        else:
            s = 1.0 - play(opp, carlsen)
        pts += s; g += 1
    print(f"vs {pid:<10} {pts:.1f}/{g}  ({100*pts/g:.0f}%)  [{time.time()-t0:.0f}s]")
    total_pts += pts; total_g += g
print(f"TOTAL vs trained top-3: {total_pts:.1f}/{total_g} = {100*total_pts/total_g:.1f}%")
