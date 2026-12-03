"""Anatomie des attaques (unités posées sur une planète tenue par l'autre camp)."""
import sys
from collections import Counter, defaultdict
from replay import load, starts_for
from sim import Game
agg = {"me": defaultdict(list), "op": defaultdict(list)}
for path in sys.argv[1:]:
    me, mp, moves = load(path)
    g = Game(mp["n"], mp["edges"], starts_for(path, me, mp, moves))
    for t in range(min(len(moves[0]), len(moves[1]))):
        acts = [moves[0][t], moves[1][t]]
        can = [g.can_assign(0), g.can_assign(1)]
        c0 = list(g.ctrl); u = [list(g.units[0]), list(g.units[1])]; tol = [list(g.tol[0]), list(g.tol[1])]
        placed = [Counter(p for p in acts[k][0] if can[k][p]) for k in (0, 1)]
        g.step(acts)
        for k in (0, 1):
            o = 1 - k; who = "me" if k == me else "op"
            for p, c in placed[k].items():
                if c0[p] != o: continue
                deficit = u[o][p] - u[k][p]          # retard avant l'attaque
                defender_can = can[o][p] and tol[o][p] > 0
                ok = g.ctrl[p] == k
                agg[who]["n"].append(1); agg[who]["ok"].append(ok)
                agg[who]["deficit"].append(deficit); agg[who]["sent"].append(c)
                agg[who]["over"].append(c - deficit)  # marge = envoyé - retard
                agg[who]["defcan"].append(defender_can)
                agg[who]["defreinf"].append(placed[o].get(p, 0) > 0)
                agg[who]["spread_same"].append(acts[k][1] is not None and p in g.adj[acts[k][1]])
for who in ("me", "op"):
    a = agg[who]; n = len(a["n"])
    if not n: continue
    m = lambda key: sum(a[key]) / n
    byover = defaultdict(lambda: [0, 0])
    for ov, ok in zip(a["over"], a["ok"]): byover[min(ov, 4)][0] += 1; byover[min(ov, 4)][1] += ok
    print(f"{'NOUS' if who=='me' else 'LUI '} attaques={n} réussite={m('ok'):.0%} retard moy={m('deficit'):.1f} envoyé moy={m('sent'):.1f} "
          f"défenseur pouvait renforcer={m('defcan'):.0%} a renforcé={m('defreinf'):.0%} avec propagation voisine={m('spread_same'):.0%}")
    print("     réussite par marge (envoyé-retard):", {k: f"{v[1]}/{v[0]}" for k, v in sorted(byover.items())})
