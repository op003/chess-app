"""Parse Carlsen PGN dataset and dump summary stats to analysis/carlsen_stats.json"""
import chess, chess.pgn, json, re, time as _t
from collections import Counter, defaultdict

FILES = ['/tmp/chess-dataset/lichess_magnus.pgn', '/tmp/chess-dataset/lichess_magnus2.pgn']
CARLSEN = {'drnykterstein', 'drdrunkenstein'}
MATE = 10000.0

def tc_class(tc):
    m = re.match(r'(\d+)\+(\d+)', tc or '')
    if not m: return 'other'
    base, inc = int(m.group(1)), int(m.group(2))
    total = base + inc * 40
    if total < 180: return 'bullet'
    if total < 480: return 'blitz'
    if total < 1500: return 'rapid'
    return 'classical'

def parse_eval(tok):
    # token like '1.84' or '#5' or '#-3' or '-0.25'
    if tok.startswith('#'):
        v = float(tok[1:])
        return MATE if v > 0 else (-MATE if v < 0 else 0.0)
    try: return max(-MATE, min(MATE, float(tok) * 100.0))
    except ValueError: return None

stats = {
    'games': 0, 'variants': Counter(), 'tc': Counter(), 'results': Counter(),
    'by_color': defaultdict(Counter),  # color -> result -> count
    'by_tc_color_score': defaultdict(lambda: [0,0.0,0]),  # tc -> [games, points, carlsen_games]
    'years': Counter(), 'months': Counter(),
    'openings_white': defaultdict(lambda: [0,0.0]), 'openings_black': defaultdict(lambda: [0,0.0]),
    'openings_white_eco': defaultdict(lambda: [0,0.0]), 'openings_black_eco': defaultdict(lambda: [0,0.0]),
    'opponents': defaultdict(lambda: {'g':0,'w':0,'l':0,'d':0,'titles':Counter(),'elos':[]}),
    'termination': Counter(), 'carlsen_mates': 0, 'got_mated': 0,
    'plies_sum': 0, 'plies_n': 0,
    'elo_carlsen': [], 'elo_opp': [],
    'eval_games': 0, 'eval_moves': 0, 'loss_sum': 0.0, 'blunder200': 0, 'blunder300': 0,
    'acpl_list': [], 'sac_games': 0,
    'clock_sum': 0.0, 'clock_n': 0,
    'wins_vs_titled': Counter(), 'vs_titled_games': 0, 'vs_titled_points': 0.0,
    'streak_w': 0, 'streak_l': 0, '_cur_w': 0, '_cur_l': 0,
    'biggest_win_elo': None, 'upset_wins': [],
}
re_eval = re.compile(r'\[%eval ([-#\d.]+)\]')
re_clk = re.compile(r'\[%clk ([\d:]+)\]')

def clk_seconds(s):
    p = s.split(':')
    try:
        if len(p) == 3: return int(p[0])*3600 + int(p[1])*60 + float(p[2])
        if len(p) == 2: return int(p[0])*60 + float(p[1])
        return float(p[0])
    except Exception: return None

games_sorted = []
t0 = _t.time()
for path in FILES:
    with open(path, encoding='utf-8', errors='ignore') as f:
        while True:
            game = chess.pgn.read_game(f)
            if game is None: break
            h = game.headers
            stats['games'] += 1
            white, black = h.get('White',''), h.get('Black','')
            wkey, bkey = white.casefold(), black.casefold()
            if wkey in CARLSEN: color, me, opp, my_elo, opp_elo, opp_title = 'white', white, black, h.get('WhiteElo'), h.get('BlackElo'), h.get('BlackTitle','')
            elif bkey in CARLSEN: color, me, opp, my_elo, opp_elo, opp_title = 'black', black, white, h.get('BlackElo'), h.get('WhiteElo'), h.get('WhiteTitle','')
            else: continue  # shouldn't happen
            result = h.get('Result','*')
            outcome = 'win' if (color=='white' and result=='1-0') or (color=='black' and result=='0-1') else ('loss' if (color=='white' and result=='0-1') or (color=='black' and result=='1-0') else ('draw' if result=='1/2-1/2' else 'other'))
            score = {'win':1.0,'loss':0.0,'draw':0.5}.get(outcome, 0.5)
            variant = h.get('Variant','Standard')
            tc = h.get('TimeControl','?'); tcc = tc_class(tc)
            eco, opening = h.get('ECO','?'), h.get('Opening','?')
            term = h.get('Termination','?')
            date = h.get('UTCDate', h.get('Date','?'))
            utctime = h.get('UTCTime', '')

            stats['variants'][variant] += 1
            stats['tc'][tcc] += 1
            stats['results'][result] += 1
            stats['by_color'][color][result] += 1
            stats['by_tc_color_score'][tcc][0] += 1
            stats['by_tc_color_score'][tcc][1] += score
            stats['termination'][term] += 1
            if date and date != '?':
                stats['years'][date[:4]] += 1
                games_sorted.append((date, utctime, result))
            try:
                if my_elo: stats['elo_carlsen'].append(int(my_elo))
                if opp_elo:
                    stats['elo_opp'].append(int(opp_elo))
                    o = stats['opponents'][opp]
                    o['g'] += 1; o['titles'][opp_title or ''] += 1
                    o['w'] += 1 if outcome=='win' else 0; o['l'] += 1 if outcome=='loss' else 0; o['d'] += 1 if outcome=='draw' else 0
                    o['elos'].append(int(opp_elo))
                    if opp_title:
                        stats['vs_titled_games'] += 1; stats['vs_titled_points'] += score
                        if outcome=='win': stats['wins_vs_titled'][opp_title] += 1
                    if outcome=='win' and my_elo and opp_elo and int(opp_elo)-int(my_elo) >= 100:
                        stats['upset_wins'].append((opp, opp_elo, my_elo, opening, date))
            except ValueError: pass

            d = stats['openings_white'] if color=='white' else stats['openings_black']
            d[opening][0] += 1; d[opening][1] += score
            de = stats['openings_white_eco'] if color=='white' else stats['openings_black_eco']
            de[eco][0] += 1; de[eco][1] += score

            # board/move-level
            board = game.board()
            plies = 0
            my_moves = []  # (eval_before, eval_after, clk_after) for Carlsen moves
            last_eval = None
            my_last_clock = None
            base_tc = re.match(r'(\d+)\+(\d+)', tc or '')
            cap = (int(base_tc.group(1)) + int(base_tc.group(2)) + 20) if base_tc else 200
            for node in game.mainline():
                mv = node.move
                if mv is None: break
                plies += 1
                mover_white = board.turn == chess.WHITE
                comment = node.comment or ''
                em = re_eval.search(comment)
                if em:
                    ev = parse_eval(em.group(1))
                    if ev is not None:
                        last_eval = ev
                cm = re_clk.search(comment)
                if cm:
                    c = clk_seconds(cm.group(1))
                    if (mover_white and color=='white') or (not mover_white and color=='black'):
                        my_last_clock = c
                        if last_eval is not None:
                            my_moves.append(last_eval)
                board.push(mv)
            stats['plies_sum'] += plies; stats['plies_n'] += 1

            if board.is_checkmate():
                loser_color = 'white' if board.turn == chess.WHITE else 'black'
                if loser_color != color: stats['carlsen_mates'] += 1
                else: stats['got_mated'] += 1

            # eval-based quality for standard variant only
            if variant == 'Standard' and len(my_moves) >= 20 and last_eval is not None:
                # sequential evals of positions after each of Carlsen's moves;
                # loss for move i = drop relative to eval after previous own move? Use pairs (prev, cur)
                losses = []
                for i in range(1, len(my_moves)):
                    prev, cur = my_moves[i-1], my_moves[i]
                    if color == 'white': loss = prev - cur
                    else: loss = cur - prev
                    loss = min(max(loss, 0), 1500)
                    losses.append(loss)
                if losses:
                    stats['eval_games'] += 1
                    stats['eval_moves'] += len(losses)
                    stats['loss_sum'] += sum(losses)
                    stats['blunder200'] += sum(1 for x in losses if x >= 200)
                    stats['blunder300'] += sum(1 for x in losses if x >= 300)
                    stats['acpl_list'].append(sum(losses)/len(losses))
                    if sum(1 for x in losses if x >= 500) and score==1.0: stats['sac_games'] += 1

            # streaks (chronological approximate: file order is fine per file; combine later)
            if outcome == 'win':
                stats['_cur_w'] += 1; stats['_cur_l'] = 0
            elif outcome == 'loss':
                stats['_cur_l'] += 1; stats['_cur_w'] = 0
            stats['streak_w'] = max(stats['streak_w'], stats['_cur_w'])
            stats['streak_l'] = max(stats['streak_l'], stats['_cur_l'])

elapsed = _t.time() - t0
print(f'parsed {stats["games"]} games in {elapsed:.1f}s')
print('variants:', dict(stats['variants']))
print('tc:', dict(stats['tc']))
print('by color:', {c: dict(v) for c,v in stats['by_color'].items()})
print('streaks: W', stats['streak_w'], 'L', stats['streak_l'])
print('checkmates: scored', stats['carlsen_mates'], '| got mated', stats['got_mated'])
print('eval-annotated games:', stats['eval_games'], '| avg loss:', stats['loss_sum']/max(1,stats['eval_moves']), 'cp | blunder>=200:', stats['blunder200'], '>=300:', stats['blunder300'])
acpl = sorted(stats['acpl_list'])
n = len(acpl)
print('ACPL per-game median:', acpl[n//2] if n else None, '| mean:', sum(acpl)/max(1,n))
if stats['elo_carlsen']:
    e = sorted(stats['elo_carlsen'])
    print('Carlsen elo min/med/max:', e[0], e[len(e)//2], e[-1])
if stats['elo_opp']:
    o = sorted(stats['elo_opp'])
    print('Opp elo min/med/max:', o[0], o[len(o)//2], o[-1])
print('vs titled: games', stats['vs_titled_games'], 'points%', 100*stats['vs_titled_points']/max(1,stats['vs_titled_games']))
print('years:', dict(sorted(stats['years'].items())))
print('upset wins (+100 elo):', len(stats['upset_wins']))
json_stats = {k: (dict(v) if isinstance(v, Counter) else v) for k, v in stats.items()}
with open('analysis/carlsen_stats.json','w') as f:
    json.dump(json_stats, f, default=str)
print('saved analysis/carlsen_stats.json')
