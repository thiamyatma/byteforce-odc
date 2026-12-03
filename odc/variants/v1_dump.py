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
    log("EDGES " + " ".join(f"{a}-{b}" for a in range(n) for b in adj[a] if a < b))
    return State(n, adj)


def read_turn(s: State) -> None:
    s.turn += 1
    for p in range(s.n):
        m, mt, o, ot, c = read_ints()
        s.my[p], s.my_tol[p], s.op[p], s.op_tol[p], s.can[p] = m, mt, o, ot, c == 1
    log("STATE " + " ".join(f"{s.my[p]},{s.my_tol[p]},{s.op[p]},{s.op_tol[p]}" for p in range(s.n)))


# ---------------------------------------------------------------- la décision


def fallback(s: State) -> list:
    """Toujours légal : 5 ids (les hors de portée sont ignorés) + NONE."""
    targets = [p for p in range(s.n) if s.can[p]] or [0]
    return [str(targets[0])] * 5 + ["NONE"]


W_THREAT = 0.15  # pénalité d'une planète à moi qu'on peut me reprendre ce tour
W_TOL = 0.05  # coût d'entamer la tolérance d'une nouvelle planète
SPREAD_MIN_GAIN = 0.5
TIME_BUDGET = 0.030  # s : au-delà, on joue ce qu'on a (limite 50 ms)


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


def decide(s: State) -> list:
    deadline = time.perf_counter() + (0.5 if s.turn == 1 else TIME_BUDGET)
    my = s.my[:]
    used = set()  # planètes où j'ai déjà assigné ce tour (tolérance déjà payée)
    plan = []
    left = 5
    cands = [p for p in range(s.n) if s.can[p]]
    while left > 0 and cands:
        best, best_ratio, best_k = None, 0.0, 0
        for p in cands:
            if time.perf_counter() > deadline:
                break
            region = [p] + s.adj[p]
            before = region_value(s, region, my)
            tol_cost = 0.0 if p in used else W_TOL
            for k in range(1, left + 1):
                my[p] += k
                gain = region_value(s, region, my) - before - tol_cost
                my[p] -= k
                ratio = gain / k
                if ratio > best_ratio + 1e-9:
                    best, best_ratio, best_k = p, ratio, k
        if best is None:
            break
        my[best] += best_k
        used.add(best)
        plan += [best] * best_k
        left -= best_k
    if left > 0:  # rien d'utile : renforcer la planète la plus menacée, sinon la plus forte
        pool = list(used) or cands
        if pool:
            p = min(pool, key=lambda q: my[q] - s.op[q])
            my[p] += left
            plan += [p] * left
            left = 0
        else:
            plan += [0] * left

    spread = "NONE"
    best_gain = SPREAD_MIN_GAIN
    for p in range(s.n):
        if time.perf_counter() > deadline:
            break
        if my[p] < 5 or not s.adj[p]:
            continue
        region = {p, *s.adj[p]}
        for r in s.adj[p]:
            region.update(s.adj[r])
        before = region_value(s, region, my)
        my[p] -= 5
        for r in s.adj[p]:
            my[r] += 1
        gain = region_value(s, region, my) - before
        my[p] += 5
        for r in s.adj[p]:
            my[r] -= 1
        if gain > best_gain:
            best_gain, spread = gain, str(p)
    return [str(p) for p in plan] + [spread]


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
