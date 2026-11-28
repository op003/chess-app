import json
s = json.load(open('analysis/carlsen_stats.json'))

def pct(x, n): return f"{100*x/n:.1f}%" if n else "-"
def table_openings(d, k=12):
    rows = sorted(d.items(), key=lambda kv: -kv[1][0])[:k]
    out = []
    for name, (g, p) in rows:
        w = p - 0.5 * sum(1 for _ in [0])  # score includes draws
        out.append((name, g, 100*p/g))
    return out

print("=== TOP OPENINGS AS WHITE ===")
for name, g, p in table_openings(s['openings_white']):
    print(f"{g:5d} games  {p:5.1f}%  {name[:60]}")
print("\n=== TOP OPENINGS AS BLACK ===")
for name, g, p in table_openings(s['openings_black']):
    print(f"{g:5d} games  {p:5.1f}%  {name[:60]}")
print("\n=== TOP OPPONENTS (by games) ===")
opps = sorted(s['opponents'].items(), key=lambda kv: -kv[1]['g'])[:12]
for name, o in opps:
    t = ''.join(sorted(set(o['titles']) - {''}))
    elo = int(sum(o['elos'])/len(o['elos'])) if o['elos'] else 0
    print(f"{o['g']:5d} games  W-L-D {o['w']}-{o['l']}-{o['d']}  elo~{elo}  {t:3s} {name[:30]}")
print("\n=== STRONGEST OPPONENTS (avg elo >= 3100, >=5 games) ===")
strong = [(n, o) for n, o in s['opponents'].items() if o['elos'] and sum(o['elos'])/len(o['elos']) >= 3100 and o['g'] >= 5]
strong.sort(key=lambda kv: -sum(kv[1]['elos'])/len(kv[1]['elos']))
for name, o in strong[:10]:
    t = ''.join(sorted(set(o['titles']) - {''}))
    elo = int(sum(o['elos'])/len(o['elos']))
    print(f"{o['g']:4d} games  W-L-D {o['w']}-{o['l']}-{o['d']}  elo~{elo}  {t:3s} {name[:30]}")
print("\n=== PER TIME CONTROL ===")
for tc, (g, p, _) in sorted(s['by_tc_color_score'].items()):
    print(f"{tc:9s} {g:6d} games  score {100*p/g:5.1f}%")
print("\n=== UPSET WINS (+100 elo) ===")
for u in s['upset_wins'][:15]:
    print(f"  {u[4]} {u[0][:28]} ({u[1]}) as {u[3][:40]} [Carlsen {u[2]}]")
print("\n=== YEARLY ===")
for y, g in sorted(s['years'].items()): print(f"{y}: {g}")
print("\ntotal:", s['games'], "| white score:", )
w = s['by_color']['white']; b = s['by_color']['black']
wp = (w['1-0'] + 0.5*w['1/2-1/2']) / sum(w.values())
bp = (b['0-1'] + 0.5*b['1/2-1/2']) / sum(b.values())
print(f"white {100*wp:.1f}% | black {100*bp:.1f}%")
avg_plies = s['plies_sum']/s['plies_n']
print("avg plies:", round(avg_plies,1))
print("mates scored:", s['carlsen_mates'], f"({100*s['carlsen_mates']/s['games']:.1f}%) | got mated:", s['got_mated'], f"({100*s['got_mated']/s['games']:.1f}%)")
print("ACPL mean:", round(sum(s['acpl_list'])/len(s['acpl_list']),2), "| blunders>=200/game:", round(s['blunder200']/s['eval_games'],2), "| >=300/game:", round(s['blunder300']/s['eval_games'],2))
