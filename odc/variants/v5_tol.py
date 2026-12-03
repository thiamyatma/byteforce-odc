"""ODC Champions 2026 Qualifications — bot Python 3.

Debug : TOUT sur stderr. Rien d'autre que l'action sur stdout.
"""

import sys
import time

# ---------------------------------------------------------------- utilitaires


def log(*args):
    print(*args, file=sys.stderr, flush=True)


def read_ints():
    return [int(x) for x in input().split()]


# ------------------------------------------------------------------- l'état


class State:
    def __init__(self, n, adj):
        self.turn = 0
        self.n = n
        self.adj = adj  # adj[p] = liste des voisins
        self.my = [0] * n
        self.my_tol = [0] * n
        self.op = [0] * n
        self.op_tol = [0] * n
        self.can = [False] * n


def read_init() -> State:
    n, e = read_ints()
    adj = [[] for _ in range(n)]
    for _ in range(e):
        a, b = read_ints()
        adj[a].append(b)
        adj[b].append(a)
    return State(n, adj)


def read_turn(s: State) -> None:
    s.turn += 1
    for p in range(s.n):
        m, mt, o, ot, c = read_ints()
        s.my[p], s.my_tol[p], s.op[p], s.op_tol[p], s.can[p] = m, mt, o, ot, c == 1


# ---------------------------------------------------------------- la décision


def fallback(s: State) -> list:
    """Toujours légal : 5 ids (les hors de portée sont ignorés) + NONE."""
    targets = [p for p in range(s.n) if s.can[p]] or [0]
    return [str(targets[0])] * 5 + ["NONE"]


W_THREAT = 0.15  # pénalité d'une planète à moi qu'on peut me reprendre ce tour
W_TOL = 0.6  # coût d'entamer la tolérance d'une planète (ressource rare : 5 par partie)
SPREAD_MIN_GAIN = 0.5
TIME_BUDGET = 0.020  # s : au-delà, on joue ce qu'on a (limite 50 ms)
PREDICT_BUDGET = 0.007  # s : part du budget pour prédire le coup adverse


def sign(v):
    return (v > 0) - (v < 0)


def op_reach(s: State, q, my) -> bool:
    """L'adversaire peut-il assigner sur q ?"""
    if s.op_tol[q] <= 0:
        return False
    if s.op[q] > 0:
        return True
    return any(s.op[r] > my[r] for r in s.adj[q])


def node_value(s: State, q, my) -> float:
    """Valeur finale de q après la règle de perte par voisinage."""
    m, o = my[q], s.op[q]
    mine_nb = opp_nb = 0
    for r in s.adj[q]:
        d = my[r] - s.op[r]
        if d > 0:
            mine_nb += 1
        elif d < 0:
            opp_nb += 1
    if m > 0 and opp_nb > mine_nb:
        m -= 1
    if o > 0 and mine_nb > opp_nb:
        o -= 1
    own = sign(m - o)
    v = float(own)
    if own > 0:
        margin = m - o
        if margin <= 5 and op_reach(s, q, my):
            v -= W_THREAT * (6 - margin) / 6
    return v


def region_value(s: State, region, my) -> float:
    return sum(node_value(s, q, my) for q in region)


SPREAD_CANDIDATES = 4  # propagations « forcées » évaluées en plus du plan de base


def tol_cost(s: State, p) -> float:
    turns_left = max(0, s.n - s.turn)
    scarcity = (6 - s.my_tol[p]) / 5
    return W_TOL * min(1.0, turns_left / 10) * scarcity


def allocate(s: State, my, left, used, cands, deadline):
    """Glouton par unité. Modifie my et used. Renvoie (plan, gain total)."""
    plan, total = [], 0.0
    while left > 0 and cands:
        best, best_ratio, best_k = None, 0.0, 0
        for p in cands:
            if time.perf_counter() > deadline:
                break
            region = [p] + s.adj[p]
            before = region_value(s, region, my)
            tc = 0.0 if p in used else tol_cost(s, p)
            for k in range(1, left + 1):
                my[p] += k
                gain = region_value(s, region, my) - before - tc
                my[p] -= k
                ratio = gain / k
                if ratio > best_ratio + 1e-9:
                    best, best_ratio, best_k = p, ratio, k
        if best is None:
            break
        my[best] += best_k
        used.add(best)
        plan += [best] * best_k
        total += best_ratio * best_k
        left -= best_k
    if left > 0:  # rien d'utile : renforcer la planète la plus menacée
        pool = list(used) or cands
        if pool:
            p = min(pool, key=lambda q: my[q] - s.op[q])
            my[p] += left
            plan += [p] * left
        else:
            plan += [0] * left
    return plan, total


def spread_region(s: State, p):
    region = {p, *s.adj[p]}
    for r in s.adj[p]:
        region.update(s.adj[r])
    return region


def apply_spread(s: State, my, p, sign_=1):
    my[p] -= 5 * sign_
    for r in s.adj[p]:
        my[r] += sign_


def best_spread(s: State, my, deadline):
    """Meilleure propagation sur un état déjà alloué. Renvoie (planète|None, gain)."""
    best, best_gain = None, SPREAD_MIN_GAIN
    for p in range(s.n):
        if time.perf_counter() > deadline:
            break
        if my[p] < 5 or not s.adj[p]:
            continue
        region = spread_region(s, p)
        before = region_value(s, region, my)
        apply_spread(s, my, p)
        gain = region_value(s, region, my) - before
        apply_spread(s, my, p, -1)
        if gain > best_gain:
            best, best_gain = p, gain
    return best, best_gain


def decide_core(s: State, deadline) -> list:
    cands = [p for p in range(s.n) if s.can[p]]

    # Option de base : allouer, puis propager si ça rapporte.
    my = s.my[:]
    plan, gain = allocate(s, my, 5, set(), cands, deadline)
    sp, sp_gain = best_spread(s, my, deadline)
    best_total = gain + (sp_gain if sp is not None else 0.0)
    best_out = (plan, sp)

    # Options forcées : compléter c à 5 unités, propager c, puis allouer le reste.
    def frontier(c):
        return sum(1 for r in s.adj[c] if s.my[r] <= s.op[r])

    spread_cands = [c for c in range(s.n)
                    if s.adj[c] and (s.my[c] >= 5 or (s.can[c] and s.my[c] >= 0))]
    spread_cands.sort(key=frontier, reverse=True)
    for c in spread_cands[:SPREAD_CANDIDATES]:
        if time.perf_counter() > deadline or frontier(c) < 2:
            break
        need = max(0, 5 - s.my[c])
        my = s.my[:]
        region = spread_region(s, c)
        before = region_value(s, region, my)
        used = set()
        forced = []
        if need:
            my[c] += need
            used.add(c)
            forced = [c] * need
        apply_spread(s, my, c)
        g = region_value(s, region, my) - before - (tol_cost(s, c) if need else 0.0)
        plan, g2 = allocate(s, my, 5 - need, used, cands, deadline)
        if g + g2 > best_total + 1e-9:
            best_total, best_out = g + g2, (forced + plan, c)

    plan, sp = best_out
    return [str(p) for p in plan] + ["NONE" if sp is None else str(sp)]


def swapped(s: State) -> State:
    """Le même état vu par l'adversaire."""
    t = State(s.n, s.adj)
    t.turn = s.turn
    t.my, t.op = s.op[:], s.my[:]
    t.my_tol, t.op_tol = s.op_tol[:], s.my_tol[:]
    ctrl_op = [s.op[p] > s.my[p] for p in range(s.n)]
    t.can = [t.my_tol[p] > 0 and (t.my[p] > 0 or any(ctrl_op[q] for q in s.adj[p]))
             for p in range(s.n)]
    return t


def predict_op(s: State, deadline):
    """Unités adverses après son coup prédit (notre glouton joué de son côté)."""
    t = swapped(s)
    lines = decide_core(t, deadline)
    op = s.op[:]
    for x in lines[:5]:
        p = int(x)
        if 0 <= p < s.n and t.can[p]:
            op[p] += 1
    if lines[5] != "NONE":
        p = int(lines[5])
        if op[p] >= 5:
            op[p] -= 5
            for q in s.adj[p]:
                op[q] += 1
    return op


def decide(s: State) -> list:
    start = time.perf_counter()
    total = 0.5 if s.turn == 1 else TIME_BUDGET
    try:
        pred = predict_op(s, start + (0.15 if s.turn == 1 else PREDICT_BUDGET))
    except Exception as exc:
        log("prediction KO", repr(exc))
        pred = s.op
    real_op = s.op
    s.op = pred  # meilleure réponse au coup adverse prédit
    try:
        return decide_core(s, start + total)
    finally:
        s.op = real_op


# ------------------------------------------------------------------ la boucle


def main():
    state = read_init()
    while True:
        read_turn(state)
        t0 = time.perf_counter()
        try:
            lines = decide(state)
            assert len(lines) == 6
        except Exception as exc:  # le bot reste en jeu
            log("ERREUR:", repr(exc))
            lines = fallback(state)
        elapsed = (time.perf_counter() - t0) * 1000
        log(f"tour {state.turn} | {elapsed:.1f} ms | {' '.join(lines)}")
        print("\n".join(lines), flush=True)


if __name__ == "__main__":
    main()
