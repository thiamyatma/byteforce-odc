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

def infer_starts(mp, moves, final=None):
    """Planètes de départ : (écart au score final du log, coups illégaux) minimal."""
    n = mp["n"]
    adj = [set() for _ in range(n)]
    for a, b in mp["edges"]:
        adj[a].add(b)
        adj[b].add(a)
    cands = [[s for s in range(n) if set(moves[k][0][0]) <= adj[s] | {s}] or list(range(n)) for k in (0, 1)]
    best = None
    for s0 in cands[0]:
        for s1 in cands[1]:
            if s0 == s1:
                continue
            g = Game(n, mp["edges"], [s0, s1])
            bad = 0
            for t in range(min(len(moves[0]), len(moves[1]))):
                for k in (0, 1):
                    can = g.can_assign(k)
                    bad += sum(1 for p in moves[k][t][0] if not (0 <= p < n and can[p]))
                g.step([moves[0][t], moves[1][t]])
            sc = g.score()
            diff = abs(sc[0] - final[0]) + abs(sc[1] - final[1]) if final else 0
            if best is None or (diff, bad) < best[0]:
                best = ((diff, bad), [s0, s1])
    return best

def final_score(path):
    m = re.search(r"scores: 0=(-?\d+) 1=(-?\d+)", open(path, encoding="utf-8").read())
    return (int(m.group(1)), int(m.group(2))) if m else None

def starts_for(path, me, mp, moves):
    """Départs [joueur 0, joueur 1] : lus dans STATE (parties avec dump) sinon déduits."""
    st = re.search(r"STATE([^\n]*)", open(path, encoding="utf-8").read())  # parties avec dump : départ lu
    if st:
        cells = [tuple(map(int, c.split(","))) for c in st.group(1).split()]
        ids = [next(i for i, c in enumerate(cells) if c[j] == 5 and c[j + 1] == 4) for j in (0, 2)]
        (diff, bad), starts = (0, 0), [ids[0], ids[1]] if me == 0 else [ids[1], ids[0]]
    else:
        (diff, bad), starts = infer_starts(mp, moves, final_score(path))
    if diff or bad: print(f"  ! rejeu incertain : écart score {diff}, coups illégaux {bad}")
    return starts

def run(path, verbose=False):
    me, mp, moves = load(path)
    n = mp["n"]
    starts = starts_for(path, me, mp, moves)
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
