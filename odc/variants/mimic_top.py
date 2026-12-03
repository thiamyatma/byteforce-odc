"""Imitation du style mesuré chez les équipes qui nous battent (logs d'arène) :
empiler sur une planète de frontière, propager souvent (dès le tour 1), défendre
ce qui est attaqué. Sert d'adversaire local, pas de bot à soumettre.
"""

import sys


def read_ints():
    return [int(x) for x in input().split()]


def main():
    n, e = read_ints()
    adj = [[] for _ in range(n)]
    for _ in range(e):
        a, b = read_ints()
        adj[a].append(b)
        adj[b].append(a)
    while True:
        rows = [read_ints() for _ in range(n)]
        my = [r[0] for r in rows]
        op = [r[2] for r in rows]
        can = [r[4] == 1 for r in rows]
        mine = [my[p] > op[p] for p in range(n)]

        def free_nb(p):
            return sum(1 for q in adj[p] if not mine[q])

        plan = []
        # défense : planète à moi que l'adversaire peut reprendre (marge <= 1)
        threatened = sorted((p for p in range(n) if mine[p] and can[p] and my[p] - op[p] <= 1 and op[p] > 0),
                            key=lambda p: my[p] - op[p])
        for p in threatened[:1]:
            plan += [p] * 2
        # empiler sur la meilleure planète de frontière (pour propager ensuite)
        hubs = [p for p in range(n) if can[p] and (my[p] > 0 or mine[p] or any(mine[q] for q in adj[p]))]
        if hubs:
            hub = max(hubs, key=lambda p: (free_nb(p), my[p]))
            plan += [hub] * (5 - len(plan))
        else:
            cands = [p for p in range(n) if can[p]] or [0]
            plan += [cands[0]] * (5 - len(plan))
        plan = plan[:5]
        after = my[:]
        for p in plan:
            if can[p]:
                after[p] += 1
        # propager depuis la planète >= 5 avec le plus de voisins non contrôlés
        srcs = [p for p in range(n) if after[p] >= 5 and free_nb(p) >= 2]
        spread = max(srcs, key=free_nb) if srcs else None
        print("\n".join(map(str, plan)) + "\n" + ("NONE" if spread is None else str(spread)), flush=True)


if __name__ == "__main__":
    main()
