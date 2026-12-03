"""Profil de jeu des deux joueurs d'une partie serveur rejouée dans sim.py.
    python style.py log1.txt [log2.txt ...]   (cartes dans maps_loss/)"""
import sys
from collections import Counter
from replay import load, starts_for
from sim import Game

def profile(path):
    me, mp, moves = load(path)
    g = Game(mp["n"], mp["edges"], starts_for(path, me, mp, moves))
    deg = [len(a) for a in g.adj]
    P = {k: Counter() for k in (0, 1)}
    T = min(len(moves[0]), len(moves[1]))
    curve = []
    for t in range(T):
        acts = [moves[0][t], moves[1][t]]
        can = [g.can_assign(0), g.can_assign(1)]
        ctrl0 = list(g.ctrl)
        units0 = [sum(g.units[0]), sum(g.units[1])]
        before = [list(g.units[0]), list(g.units[1])]
        for k in (0, 1):
            o = 1 - k
            placed = Counter(p for p in acts[k][0] if can[k][p])
            P[k]["placed"] += sum(placed.values())
            P[k]["distinct"] += len(placed)
            for p, c in placed.items():
                kind = "own" if ctrl0[p] == k else ("opp" if ctrl0[p] == o else "neutral")
                P[k]["to_" + kind] += c
                if kind == "own":
                    if any(ctrl0[q] == o for q in g.adj[p]): P[k]["to_own_front"] += c
                    else: P[k]["to_own_interior"] += c
            P[k]["attack_planets"] += sum(1 for p in placed if ctrl0[p] == o)
            sp = acts[k][1]
            if sp is not None and before[k][sp] + placed.get(sp, 0) >= 5:
                P[k]["spreads"] += 1; P[k]["spread_deg"] += deg[sp]
                P[k]["spread_neutral_nb"] += sum(1 for q in g.adj[sp] if ctrl0[q] == -1)
                if t < 10: P[k]["spreads_t10"] += 1
            P[k]["_placed_now"] = placed
        g.step(acts)
        for k in (0, 1):
            o = 1 - k
            for p in P[k]["_placed_now"]:
                if ctrl0[p] == o:
                    P[k]["attack_ok"] += g.ctrl[p] == k
            exp = sum(before[k]) + sum(P[k]["_placed_now"].values())
            sp = acts[k][1]
            if sp is not None and before[k][sp] + P[k]["_placed_now"].get(sp, 0) >= 5:
                exp += deg[sp] - 5
            P[k]["bleed"] += exp - sum(g.units[k])
        s = g.score()
        curve.append((t + 1, s[me], s[1 - me], sum(g.units[me]), sum(g.units[1 - me])))
    for k in (0, 1): del P[k]["_placed_now"]
    return me, mp["n"], T, P, curve

def fmt(P, T):
    pl = max(1, P["placed"])
    return (f"place/planète {P['placed']/max(1,P['distinct']):.2f} | own {P['to_own']/pl:.0%} "
            f"(front {P['to_own_front']/pl:.0%} int {P['to_own_interior']/pl:.0%}) neutre {P['to_neutral']/pl:.0%} "
            f"adv {P['to_opp']/pl:.0%} | attaques ok {P['attack_ok']}/{P['attack_planets']} | "
            f"spreads {P['spreads']} (t<10: {P['spreads_t10']}, deg moy {P['spread_deg']/max(1,P['spreads']):.1f}, "
            f"voisins neutres {P['spread_neutral_nb']/max(1,P['spreads']):.1f}) | saignée {P['bleed']}")

if __name__ == "__main__":
    for path in sys.argv[1:]:
        me, n, T, P, curve = profile(path)
        print(f"== {path}  n={n}  final {curve[-1][1]}-{curve[-1][2]} (nous-lui)")
        print("  NOUS :", fmt(P[me], T))
        print("  LUI  :", fmt(P[1 - me], T))
        step = max(1, len(curve) // 6)
        print("  courbe (t ctrl nous-lui, unités nous-lui):", " ".join(f"t{c[0]}:{c[1]}-{c[2]}/{c[3]}-{c[4]}" for c in curve[::step]))
