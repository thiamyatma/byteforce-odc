"""Rejoue une partie serveur (log texte + carte logs/maps/<seed>.json) dans sim.py.
    python replay.py logs/c12/<id>.txt [verbose]"""
import json, re, sys
from sim import Game

def load(path):
    log = open(path, encoding="utf-8").read()
    me = int(re.search(r"^  (\d) .*\(me", log, re.M).group(1))
    seed = re.search(r"seed=(-?\d+)", log).group(1)
    mp = json.load(open(f"maps_loss/{seed}.json"))
    moves = {0: [], 1: []}
    for m in re.finditer(r"^frame \d+ agent (\d)\n((?:  .*\n|      .*\n)*)", log, re.M):
        a, body = int(m.group(1)), m.group(2)
        so = re.search(r"  stdout: (.*)\n((?:      .*\n)*)", body)
        if not so: continue
        lines = [so.group(1)] + [l.strip() for l in so.group(2).splitlines()]
        tg = [int(x) for x in lines[:5]]
        sp = None if lines[5] == "NONE" else int(lines[5])
        moves[a].append((tg, sp))
    return me, mp, moves

def run(path, verbose=False):
    me, mp, moves = load(path)
    n = mp["n"]
    starts = [moves[0][0][0][0], moves[1][0][0][0]]
    g = Game(n, mp["edges"], starts)
    deg = [len(a) for a in g.adj]
    rows = []
    stats = {k: dict(spreads=0, spdeg=0, bleed=0, wasted=0) for k in (0, 1)}
    for t in range(min(len(moves[0]), len(moves[1]))):
        acts = [moves[0][t], moves[1][t]]
        before = [list(g.units[0]), list(g.units[1])]
        can = [g.can_assign(0), g.can_assign(1)]
        for k in (0, 1):
            sp = acts[k][1]
            add = sum(1 for p in acts[k][0] if can[k][p])
            stats[k]["wasted"] += 5 - add
        g.step(acts)
        for k in (0, 1):
            sp = acts[k][1]
            spread_ok = sp is not None and (before[k][sp] + acts[k][0].count(sp)) >= 5
            if spread_ok: stats[k]["spreads"] += 1; stats[k]["spdeg"] += deg[sp]
            exp = sum(before[k]) + sum(1 for p in acts[k][0] if can[k][p]) - (5 - deg[sp] if spread_ok else 0) * 1
            stats[k]["bleed"] += exp - sum(g.units[k])
        s = g.score()
        rows.append((t + 1, s[me], s[1 - me], sum(g.units[me]), sum(g.units[1 - me])))
        if verbose:
            print(f"t{t+1:3d} ctrl {s[me]:2d}-{s[1-me]:2d} units {sum(g.units[me]):3d}-{sum(g.units[1-me]):3d}  me {acts[me]}  op {acts[1-me]}")
    return me, n, rows, stats, deg

if __name__ == "__main__":
    me, n, rows, st, deg = run(sys.argv[1], len(sys.argv) > 2)
    print("n", n, "final", rows[-1][1:3], "| me", st[me], "| op", st[1 - me])
    for r in rows[:: max(1, len(rows) // 10)]: print("  t%d ctrl %d-%d units %d-%d" % r)
