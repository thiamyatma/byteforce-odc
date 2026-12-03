"""Diagnostic chiffré d'une partie rejouée avec variants/v1_dump.py.

    python analyze.py logs/replay_<game>.json

Reconstruit l'état de chaque tour (lignes STATE du stderr) et mesure, pour moi
et pour l'adversaire :
  - attaque : unités envoyées sur une planète adverse (op > my) et résultat au
    tour suivant (prise ou échec = unités gaspillées) ;
  - production : planètes à moi avec >= 5 unités (capables de propager),
    combien perdues au profit de l'adversaire ;
  - expansion exposée : unités posées sur une planète dont les voisins adverses
    sont plus nombreux que les miens (perte de 1 unité/tour garantie), et
    distance BFS au départ ;
  - saignée : unités perdues par la règle de voisinage, déduites du bilan.
Puis le tour de bascule : dernier passage de l'écart de contrôle de >= 0 à < 0.
"""

import json
import re
import sys
from collections import deque


def parse(path):
    d = json.load(open(path, encoding="utf-8"))
    log = d["log"]
    me = int(re.search(r"^  (\d) .*\(me", log, re.M).group(1))
    edges, states, my_out, op_out = None, [], [], []
    for m in re.finditer(r"frame (\d+) agent (\d)\n((?:  .*\n|      .*\n)*)", log):
        _, a, body = m.groups()
        a = int(a)
        body = re.sub(r"\n      ", "\n", body)
        so = re.search(r"stdout: ((?:.*\n){6})", body)
        lines = so.group(1).split() if so else []
        if a == me:
            e = re.search(r"EDGES (.*)", body)
            if e:
                edges = [tuple(map(int, x.split("-"))) for x in e.group(1).split()]
            st = re.search(r"STATE (.*)", body)
            if st:
                states.append([tuple(map(int, x.split(","))) for x in st.group(1).split()])
            my_out.append(lines)
        else:
            op_out.append(lines)
    score = re.search(r"scores: (.*)", log).group(1)
    return me, edges, states, my_out, op_out, score


def owner(st, p):  # +1 moi, -1 adversaire, 0 neutre
    m, _, o, _ = st[p]
    return (m > o) - (m < o)


def bfs(adj, src):
    dist = {src: 0}
    q = deque([src])
    while q:
        u = q.popleft()
        for v in adj[u]:
            if v not in dist:
                dist[v] = dist[u] + 1
                q.append(v)
    return dist


def side_metrics(adj, states, outs, side):
    """side=+1 : moi (colonnes 0,1) ; side=-1 : adversaire (colonnes 2,3)."""
    iu = 0 if side == 1 else 2
    start = max(range(len(adj)), key=lambda p: states[0][p][iu])
    dist = bfs(adj, start)
    rows = []
    for t in range(len(states) - 1):
        st, nx = states[t], states[t + 1]
        out = outs[t] if t < len(outs) else []
        targets = [int(x) for x in out[:5] if x.lstrip("-").isdigit()]
        spread = out[5] if len(out) > 5 else "NONE"
        r = {"t": t + 1, "att_units": 0, "att_fail_units": 0, "exposed_units": 0,
             "far_units": 0, "prod_lost": 0, "ignored": 0, "tol_used": len(set(targets)), "spread": spread != "NONE"}
        valid = []
        for p in targets:
            ok = 0 <= p < len(adj) and st[p][iu + 1] > 0 and (
                st[p][iu] > 0 or any(owner(st, q) == side for q in adj[p]))
            if ok:
                valid.append(p)
            else:
                r["ignored"] += 1
        for p in valid:
            mine, theirs = st[p][iu], st[p][2 - iu]
            nb_mine = sum(1 for q in adj[p] if owner(st, q) == side)
            nb_opp = sum(1 for q in adj[p] if owner(st, q) == -side)
            if theirs > mine:  # attaque
                r["att_units"] += 1
                if owner(nx, p) != side:
                    r["att_fail_units"] += 1
            if nb_opp > nb_mine:
                r["exposed_units"] += 1
            if dist.get(p, 99) >= 4:
                r["far_units"] += 1
        for p in range(len(adj)):  # production perdue
            if owner(st, p) == side and st[p][iu] >= 5 and owner(nx, p) == -side:
                r["prod_lost"] += 1
        # saignée = attendu - observé (attendu : +5 assignés, +/- propagation)
        total, total_nx = sum(x[iu] for x in st), sum(x[iu] for x in nx)
        expected = total + len(valid)
        if spread != "NONE" and spread.isdigit():
            src = int(spread)
            if st[src][iu] + valid.count(src) >= 5:
                expected += len(adj[src]) - 5
        r["bleed"] = max(0, expected - total_nx)
        r["ctrl"] = sum(1 for p in range(len(adj)) if owner(nx, p) == side)
        r["units"] = total_nx
        rows.append(r)
    return rows


def main():
    me, edges, states, my_out, op_out, score = parse(sys.argv[1])
    n = len(states[0])
    adj = [[] for _ in range(n)]
    for a, b in edges:
        adj[a].append(b)
        adj[b].append(a)
    mine = side_metrics(adj, states, my_out, 1)
    theirs = side_metrics(adj, states, op_out, -1)
    print(f"score final {score} (moi = agent {me}), {n} planètes, {len(edges)} liens, {len(states)} tours lus")
    print("tour | ctrl moi-adv | unités moi-adv | attaque moi(échec) adv(échec) | exposées moi/adv | "
          "loin moi/adv | saignée moi/adv | prod perdue moi/adv | tol moi/adv | spread moi/adv")
    diffs = []
    for a, b in zip(mine, theirs):
        diffs.append(a["ctrl"] - b["ctrl"])
        print(f"{a['t']:>4} | {a['ctrl']:>3}-{b['ctrl']:<3} {a['ctrl'] - b['ctrl']:+3} | {a['units']:>3}-{b['units']:<3} | "
              f"{a['att_units']}({a['att_fail_units']}) {b['att_units']}({b['att_fail_units']}) | "
              f"{a['exposed_units']}/{b['exposed_units']} | {a['far_units']}/{b['far_units']} | "
              f"{a['bleed']}/{b['bleed']} | {a['prod_lost']}/{b['prod_lost']} | {a['tol_used']}/{b['tol_used']} | "
              f"{int(a['spread'])}/{int(b['spread'])}")
    tip = None
    for i in range(1, len(diffs)):
        if diffs[i - 1] >= 0 > diffs[i]:
            tip = i
    drop = min(range(1, len(diffs)), key=lambda i: diffs[i] - diffs[i - 1]) if len(diffs) > 1 else 0

    def tot(rows, k, upto=None):
        return sum(r[k] for r in rows[:upto])

    print(f"\nbascule (dernier passage >=0 -> <0) : tour {mine[tip]['t'] if tip is not None else 'aucune (jamais devant)'}")
    print(f"plus forte chute : tour {mine[drop]['t']} ({diffs[drop - 1]:+d} -> {diffs[drop]:+d})")
    for label, rows in (("moi", mine), ("adv", theirs)):
        au = tot(rows, "att_units")
        print(f"{label}: attaque {au} unités dont {tot(rows, 'att_fail_units')} en échec "
              f"({100 * tot(rows, 'att_fail_units') / au if au else 0:.0f}%) | exposées {tot(rows, 'exposed_units')} | "
              f"loin(>=4) {tot(rows, 'far_units')} | saignée {tot(rows, 'bleed')} | prod perdue {tot(rows, 'prod_lost')} | "
              f"tolérance consommée {tot(rows, 'tol_used')} | propagations {tot(rows, 'spread')} | "
              f"unités ignorées (hors portée) {tot(rows, 'ignored')}")


if __name__ == "__main__":
    main()
