import sys
from replay import load, starts_for
from sim import Game
def split(path):
    me, mp, moves = load(path)
    g = Game(mp["n"], mp["edges"], starts_for(path, me, mp, moves))
    res = {k: {"mine": 0, "theirs": 0, "neutral": 0} for k in (0, 1)}
    for t in range(min(len(moves[0]), len(moves[1]))):
        g.step([moves[0][t], moves[1][t]])
        # recompute the bleed set from post-step ctrl is approximate: re-derive using ctrl after spread
        for k in (0, 1):
            for p in range(g.n):
                if g.units[k][p] > 0:
                    ck = sum(1 for q in g.adj[p] if g.ctrl[q] == k)
                    co = sum(1 for q in g.adj[p] if g.ctrl[q] == 1 - k)
                    if co > ck:
                        c = g.ctrl[p]
                        res[k]["mine" if c == k else ("neutral" if c == -1 else "theirs")] += 1
    return me, res
for p in sys.argv[1:]:
    me, r = split(p)
    print(p[-13:-4], "me", r[me], "op", r[1 - me])
