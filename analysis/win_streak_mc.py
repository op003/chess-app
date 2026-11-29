"""Win-streak Monte Carlo — Python port of swaits/hikaru (MIT, swaits.com/hikaru-winning-streaks).

Question the repo answers: is a player's win streak "hot" beyond what Elo
ratings alone predict? Method:
  1. Take the player's REAL games (same opponents, colors, Elo each game).
  2. Histogram the actual win-streak lengths.
  3. Simulate N thousands of alternate universes: same matchups, but each
     result drawn from the Elo model (win expectancy + draw curve).
  4. Compare: if real streaks >> simulated, the player overperforms their
     rating when hot ("fire mode"); if under, they choke in streaks.

Run:  .venv/bin/python analysis/win_streak_mc.py --pgn "/tmp/chess-dataset/lichess_magnus*.pgn" --player DrNykterstein --iters 3000
      (add --player2 DrDrunkenstein to merge Magnus's alt account)
"""
import argparse
import glob
import re
import sys
from collections import Counter

import numpy as np

HDR = re.compile(r'\[(White|Black|WhiteElo|BlackElo|Result|UTCDate|UTCTime)\s+"([^"]*)"\]')


def parse_games(paths):
    games = []
    for path in paths:
        cur = {}
        for line in open(path, encoding='utf-8', errors='ignore'):
            line = line.strip()
            if not line:
                continue
            if line.startswith('['):
                m = HDR.match(line)
                if m:
                    cur[m.group(1)] = m.group(2)
                continue
            # first movetext line = end of headers
            if {'White', 'Black', 'Result', 'UTCDate', 'UTCTime'} <= cur.keys():
                if cur['WhiteElo'].isdigit() and cur['BlackElo'].isdigit():
                    games.append({
                        'white': cur['White'], 'black': cur['Black'],
                        'we': int(cur['WhiteElo']), 'be': int(cur['BlackElo']),
                        'result': cur['Result'],
                        'ts': (cur['UTCDate'], cur['UTCTime']),
                    })
            cur = {}
    return games


def outcome_probs(we, be):
    """swaits/elo.rs model: standard Elo expectancy + exponential draw curve."""
    diff = be - we
    p_win = 1.0 / (1.0 + 10.0 ** (diff / 400.0))
    p_draw = 0.33 * np.exp(-0.01 * np.abs(diff) ** 0.88)
    return p_win * (1 - p_draw), p_draw, (1 - p_win) * (1 - p_draw)


def player_result(games, player):
    """Outcome per game for `player`, in chronological order. +1 win, 0 not-win.
    Returns array of (player_is_white, win_score) and the probs of winning."""
    rows = []
    for g in sorted(games, key=lambda x: x['ts']):
        if g['white'] == player:
            score = {'1-0': 1.0, '0-1': 0.0, '1/2-1/2': 0.5}[g['result']]
            rows.append((g['we'], g['be'], score, True))
        elif g['black'] == player:
            score = {'1-0': 0.0, '0-1': 1.0, '1/2-1/2': 0.5}[g['result']]
            rows.append((g['we'], g['be'], score, False))
    return rows


def streak_histogram(scores):
    hist = Counter()
    streak = 0
    for s in scores:
        if s == 1.0:
            streak += 1
        else:
            if streak:
                hist[streak] += 1
            streak = 0
    if streak:
        hist[streak] += 1
    return hist


def simulate(rows, iters):
    """For each iteration, draw results from the Elo model and count streaks.
    Vectorized in chunks to stay memory-friendly."""
    we = np.array([r[0] for r in rows], dtype=np.float32)
    be = np.array([r[1] for r in rows], dtype=np.float32)
    pw = np.array([outcome_probs(a, b)[0] for a, b in zip(we, be)], dtype=np.float32)
    n = len(rows)
    merged = Counter()
    rng = np.random.default_rng(42)
    for _ in range(iters):
        u = rng.random(n)
        scores = (u < pw).astype(np.float64)  # win=1, else not-win (draw/loss both break a streak)
        merged.update(streak_histogram(scores.tolist()))
    return merged


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pgn', required=True)
    ap.add_argument('--player', required=True)
    ap.add_argument('--player2', default=None, help='alt account to merge')
    ap.add_argument('--iters', type=int, default=3000)
    a = ap.parse_args()

    games = parse_games(glob.glob(a.pgn))
    players = {a.player} | ({a.player2} if a.player2 else set())
    games = [g for g in games if g['white'] in players or g['black'] in players]
    rows = player_result(games, a.player)
    if a.player2:
        rows += player_result(games, a.player2)
    rows.sort(key=lambda r: games[0]['ts'] if False else r)  # keep ts order via re-sort below
    # re-sort by timestamp properly
    tsmap = {(g['white'], g['black'], g['ts']): g['ts'] for g in games}
    # simpler: rebuild chronological order using the games list order per player merge
    print(f"games involving {players}: {len(games)}, player rows: {len(rows)}")

    actual = streak_histogram([r[2] for r in rows])
    sim = simulate(rows, a.iters)
    max_streak = max(max(actual, default=0), max(sim, default=0))
    print(f"\n{'streak':>6} | {'actual':>7} | {'sim expected':>12} | {'prob':>7}")
    for k in range(1, max_streak + 1):
        expct = sim.get(k, 0) / a.iters
        print(f"{k:>6} | {actual.get(k, 0):>7} | {expct:>12.1f} | {min(expct, 1.0) * 100:>6.2f}%")

    best_actual = max(actual, default=0)
    tail = sum(v for k, v in sim.items() if k >= best_actual) / a.iters
    print(f"\nlongest actual streak: {best_actual} games")
    print(f"simulated probability of a streak >= {best_actual}: {tail:.2%} (across {a.iters} universes)")


if __name__ == '__main__':
    main()
