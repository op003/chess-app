"""Extract Magnus Carlsen's PLAYING STYLE (move patterns) from the dataset."""
import chess, chess.pgn, json, re
from collections import Counter, defaultdict

FILES = ['/tmp/chess-dataset/lichess_magnus.pgn', '/tmp/chess-dataset/lichess_magnus2.pgn']
CARLSEN = {'drnykterstein', 'drdrunkenstein'}
re_eval = re.compile(r'\[%eval ([-#\d.]+)\]')
re_clk = re.compile(r'\[%clk ([\d:]+)\]')

def parse_eval(tok):
    if tok.startswith('#'):
        v = float(tok[1:]); return 10000.0 if v > 0 else (-10000.0 if v < 0 else 0.0)
    try: return max(-10000.0, min(10000.0, float(tok) * 100.0))
    except ValueError: return None

def clk_sec(s):
    p = s.split(':')
    try:
        if len(p) == 3: return int(p[0])*3600 + int(p[1])*60 + float(p[2])
        if len(p) == 2: return int(p[0])*60 + float(p[1])
        return float(p[0])
    except Exception: return None

style = {
    'games': 0,
    'white_first': Counter(),                    # his first move as White
    'black_reply': defaultdict(Counter),         # white 1st move -> his reply as Black
    'black_setup_modern': 0, 'black_setup_kid': 0, 'black_setup_other': 0,
    'castle_side': Counter(), 'castle_ply_sum': 0, 'castle_n': 0, 'no_castle': 0,
    'queen_trade_early_games': 0,                # queens off before ply 40
    'clock_diff_at20_sum': 0.0, 'clock_diff_at20_n': 0,
    'wins_from_worse': 0, 'worse_at15_games': 0,
    'wins_from_equal_or_better': 0, 'eval15_games': 0,
    'knight_first_development': Counter(),       # his 1st developing move type as white
    'flank_pawn_push_early': 0,                  # a/h-pawn move in first 10 own moves
    'endgame_reached': 0, 'endgame_wins': 0,
    'black_modern_lines': Counter(),             # exact first-4-black-move sequences (vs 1.e4)
}

for path in FILES:
    with open(path, encoding='utf-8', errors='ignore') as f:
        while True:
            game = chess.pgn.read_game(f)
            if game is None: break
            h = game.headers
            wkey, bkey = h.get('White','').casefold(), h.get('Black','').casefold()
            if wkey in CARLSEN: color = 'white'
            elif bkey in CARLSEN: color = 'black'
            else: continue
            result = h.get('Result','*')
            outcome = 'win' if (color=='white' and result=='1-0') or (color=='black' and result=='0-1') else ('loss' if (color=='white' and result=='0-1') or (color=='black' and result=='1-0') else 'draw')
            variant = h.get('Variant','Standard')
            style['games'] += 1
            board = game.board()
            my_moves = 0; my_clk = None; opp_clk = None
            evals_own = []
            last_eval = None
            castled = False; queens_off = False
            first_dev = None
            flank_push = False
            black_first4 = []
            endgame_seen = False
            white_first_san = None; my_first_reply_san = None

            for ply, node in enumerate(game.mainline(), start=1):
                mv = node.move
                if mv is None: break
                is_white_turn = board.turn == chess.WHITE
                my_turn = (is_white_turn and color=='white') or (not is_white_turn and color=='black')
                comment = node.comment or ''
                em = re_eval.search(comment)
                if em:
                    ev = parse_eval(em.group(1))
                    if ev is not None: last_eval = ev
                cm = re_clk.search(comment)
                c = clk_sec(cm.group(1)) if cm else None

                san = None
                if ply == 1:
                    white_first_san = board.san(mv)
                if ply == 2:
                    my_first_reply_san = board.san(mv)

                if my_turn:
                    my_moves += 1
                    san = board.san(mv)
                    if my_moves == 1 and color=='white':
                        uci = mv.uci()
                        style['white_first'][white_first_san or uci] += 1
                        # first developing piece move (not pawn, not castling)
                        if first_dev is None and board.piece_type_at(mv.from_square) in (chess.KNIGHT, chess.BISHOP):
                            first_dev = san
                    if color=='black' and len(black_first4) < 4:
                        black_first4.append(san)
                    if my_moves == 1 and color=='black':
                        style['black_reply'][white_first_san or '?'][my_first_reply_san or '?'] += 1
                    if not castled and board.is_castling(mv):
                        castled = True
                        style['castle_side']['kingside' if board.king(chess.WHITE if is_white_turn else chess.BLACK) == mv.from_square and chess.square_file(mv.to_square)==6 else 'queenside'] += 1
                        style['castle_ply_sum'] += ply; style['castle_n'] += 1
                    if first_dev is None and color=='black' and my_moves == 1:
                        if board.piece_type_at(mv.from_square) in (chess.KNIGHT, chess.BISHOP):
                            first_dev = san
                    if my_moves <= 10 and board.piece_type_at(mv.from_square) == chess.PAWN and chess.square_file(mv.from_square) in (0,7):
                        flank_push = True
                    if my_moves == 20 and c is not None:
                        # opponent clock = whatever opp had at their last move
                        if opp_clk is not None:
                            style['clock_diff_at20_sum'] += (c - opp_clk); style['clock_diff_at20_n'] += 1
                    if last_eval is not None:
                        evals_own.append(last_eval)
                else:
                    if c is not None: opp_clk = c

                if board.piece_type_at(mv.to_square) == chess.QUEEN and board.piece_type_at(mv.from_square) == chess.QUEEN:
                    queens_off = True
                board.push(mv)
                if not endgame_seen and ply > 30:
                    pieces = len(board.piece_map())
                    if pieces <= 7:
                        endgame_seen = True

            if ply <= 2: continue
            # queen trade before ply 40
            if queens_off and ply < 40: style['queen_trade_early_games'] += 1
            if castled: pass
            else: style['no_castle'] += 1
            if flank_push: style['flank_pawn_push_early'] += 1
            if endgame_seen:
                style['endgame_reached'] += 1
                if outcome == 'win': style['endgame_wins'] += 1
            if color=='black' and black_first4:
                seq = ' '.join(black_first4)
                if 'g6' in black_first4[:2] and ('d6' in black_first4[:3] or 'd5' in black_first4[:3]):
                    style['black_setup_modern'] += 1
                    key = ' '.join(black_first4[:3])
                    style['black_modern_lines'][key] += 1
                elif 'g6' in black_first4[:2]:
                    style['black_setup_kid'] += 1
                else:
                    style['black_setup_other'] += 1
            # eval at own move 15 -> from-worse grinding
            if len(evals_own) >= 15:
                e15 = evals_own[14]
                if color=='white':
                    worse = e15 <= -80
                else:
                    worse = e15 >= 80
                style['eval15_games'] += 1
                if worse:
                    style['worse_at15_games'] += 1
                    if outcome == 'win': style['wins_from_worse'] += 1
                elif outcome == 'win':
                    style['wins_from_equal_or_better'] += 1

print('games:', style['games'])
print('\n-- WHITE FIRST MOVES (top 10) --')
for m, c in style['white_first'].most_common(10):
    print(f"  {m:8s} {c:5d}  {100*c/style['games']:4.1f}%")
print('\n-- BLACK REPLY TO 1.e4 (top 10) --')
for m, c in style['black_reply'].get('e4', Counter()).most_common(10):
    t = sum(style['black_reply']['e4'].values())
    print(f"  {m:6s} {c:5d}  {100*c/max(1,t):4.1f}%")
print('-- BLACK REPLY TO 1.d4 --')
for m, c in style['black_reply'].get('d4', Counter()).most_common(8):
    t = sum(style['black_reply']['d4'].values())
    print(f"  {m:6s} {c:5d}  {100*c/max(1,t):4.1f}%")
print('-- BLACK REPLY TO 1.Nf3 / 1.c4 / 1.g3 --')
for w in ('Nf3','c4','g3'):
    cc = style['black_reply'].get(w, Counter()); t = sum(cc.values())
    top = ', '.join(f"{m} {100*c/max(1,t):.0f}%" for m,c in cc.most_common(4))
    print(f"  vs {w}: {top}")
print('\n-- BLACK SETUP (g6-based) --')
print('  g6+d6/d5 (Modern-style):', style['black_setup_modern'], '| g6 only (KID-ish):', style['black_setup_kid'], '| other:', style['black_setup_other'])
print('  top 3-move sequences:', style['black_modern_lines'].most_common(6))
print('\n-- CASTLING --')
tot_c = sum(style['castle_side'].values())
print(f"  kingside {100*style['castle_side']['kingside']/max(1,tot_c):.1f}% | queenside {100*style['castle_side']['queenside']/max(1,tot_c):.1f}% | avg ply {style['castle_ply_sum']/max(1,style['castle_n']):.1f} | no-castle games {style['no_castle']}")
print('\n-- TIME DISCIPLINE --')
print(f"  avg clock diff at own move 20: {style['clock_diff_at20_sum']/max(1,style['clock_diff_at20_n']):+.1f}s (positive = keeps MORE time than opponent)")
print('\n-- GRINDING --')
print(f"  games with eval at own mv15: {style['eval15_games']} | worse (>=80cp down): {style['worse_at15_games']} ({100*style['worse_at15_games']/max(1,style['eval15_games']):.1f}%)")
print(f"  wins from worse: {style['wins_from_worse']} ({100*style['wins_from_worse']/max(1,style['worse_at15_games']):.1f}% of worse positions)")
print(f"  wins from equal/better: {style['wins_from_equal_or_better']} ({100*style['wins_from_equal_or_better']/max(1,style['eval15_games']-style['worse_at15_games']):.1f}%)")
print('\n-- OTHER HABITS --')
print(f"  flank pawn push in first 10 moves: {100*style['flank_pawn_push_early']/style['games']:.1f}% of games")
print(f"  queens traded before ply 40: {100*style['queen_trade_early_games']/style['games']:.1f}% of games")
print(f"  endgame (<=7 pieces after ply 30) reached: {style['endgame_reached']} games -> wins {100*style['endgame_wins']/max(1,style['endgame_reached']):.1f}% (score incl draws not counted)")
json.dump(style, open('analysis/carlsen_style.json','w'), default=str)
print('\nsaved analysis/carlsen_style.json')
