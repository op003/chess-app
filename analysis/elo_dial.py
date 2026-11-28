"""How much does Elo conditioning change play strength? maia3-5m at various Elo vs trained bot."""
import sys, time
sys.path.insert(0, '/home/user/chess-app'); sys.path.insert(0, '/tmp/maia')
import chess
from maia3_lib import make_session, predict
from app.engine.bot import ChessBot
from app.engine.evaluator import Evaluator, EvalWeights

sess = make_session('/tmp/chessarrow/maia3-5m.fp16.onnx')
def maia_move(board, elo):
    sc, _ = predict(sess, board, elo, elo)
    return sc[0][1] if sc else None
anchor = Evaluator(EvalWeights())
def adjudicate(board):
    white = anchor.evaluate(board)
    side = white if board.turn == chess.WHITE else -white
    return 1.0 if side >= 150 else (0.0 if side <= -150 else 0.5)
def play(elo, opp_bot, maia_white):
    board = chess.Board()
    while not board.is_game_over(claim_draw=False):
        if (board.turn == chess.WHITE) == maia_white:
            mv = maia_move(board, elo)
        else:
            mv, _ = opp_bot.choose_move(board, depth=2, max_time=0.35)
        board.push(mv)
        if board.ply() >= 80: return adjudicate(board)
    r = board.result(claim_draw=False)
    s = {'1-0': 1.0, '0-1': 0.0, '1/2-1/2': 0.5}[r]
    return s if maia_white else 1.0 - s
def run(elo, opp_bot, games=8):
    pts = 0.0
    for i in range(games):
        pts += play(elo, opp_bot, i % 2 == 0)
    return pts, games
trained = ChessBot('trained', custom_weights=EvalWeights.load('weights/trained_trained.json'))
tp=tg=0
for elo in (800, 1000, 1200, 1400):
    p, g = run(elo, trained)
    tp += p; tg += g
    print(f"maia3-5m elo{elo}: {p:.1f}/{g} ({100*p/g:.0f}%)", flush=True)
print(f"TOTAL: {tp:.1f}/{tg} = {100*tp/tg:.1f}%")
