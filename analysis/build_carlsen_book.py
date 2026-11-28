"""Build position-keyed opening book from Carlsen's real Lichess games.
For each position (within first 16 plies) where it was CARLSEN's turn,
record the move he chose. Keep positions seen >= MIN_COUNT."""
import chess, chess.pgn, json
from collections import defaultdict

FILES = ['/tmp/chess-dataset/lichess_magnus.pgn', '/tmp/chess-dataset/lichess_magnus2.pgn']
CARLSEN = {'drnykterstein', 'drdrunkenstein'}
MAX_PLIES = 16
MIN_COUNT = 4

book = defaultdict(lambda: defaultdict(int))  # poskey -> move -> count
games_scanned = 0; book_games = 0
for path in FILES:
    with open(path, encoding='utf-8', errors='ignore') as f:
        while True:
            game = chess.pgn.read_game(f)
            if game is None: break
            h = game.headers
            wkey, bkey = h.get('White','').casefold(), h.get('Black','').casefold()
            if wkey in CARLSEN: color = chess.WHITE
            elif bkey in CARLSEN: color = chess.BLACK
            else: continue
            games_scanned += 1
            if h.get('Variant','Standard') != 'Standard': continue
            book_games += 1
            board = game.board()
            for ply, node in enumerate(game.mainline(), start=1):
                if ply > MAX_PLIES: break
                mv = node.move
                if mv is None: break
                if board.turn == color:
                    key = ' '.join(board.fen().split()[:4])
                    book[key][mv.uci()] += 1
                board.push(mv)

# prune + argmax
out = {}
for key, moves in book.items():
    best_move, n = max(moves.items(), key=lambda kv: kv[1])
    if n >= MIN_COUNT:
        out[key] = {"move": best_move, "n": n, "alt": dict(moves)}
print('games scanned:', games_scanned, '| book positions:', len(out))
import statistics
ns = [v['n'] for v in out.values()]
print('count distribution: median', statistics.median(ns), '| max', max(ns), '| sum', sum(ns))
with open('app/engine/carlsen_book.json', 'w') as f:
    json.dump(out, f, separators=(',', ':'))
import os
print('file size:', os.path.getsize('app/engine/carlsen_book.json')//1024, 'KB')

# sanity: start position
start = ' '.join(chess.Board().fen().split()[:4])
print('start position book:', out.get(start))
e4 = chess.Board(); e4.push_uci('e2e4')
k = ' '.join(e4.fen().split()[:4])
print('after 1.e4 (his reply):', out.get(k))
d4 = chess.Board(); d4.push_uci('d2d4')
k = ' '.join(d4.fen().split()[:4])
print('after 1.d4 (his reply):', out.get(k))
