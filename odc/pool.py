"""Candidat contre un pool : python pool.py CAND.py [n_maps] [workers] -- OPP1.py OPP2.py ...

Même cartes (sièges inversés) pour chaque adversaire. Affiche une ligne par
adversaire puis le total.
"""

import statistics
import sys
from concurrent.futures import ProcessPoolExecutor

import arena


def main():
    sep = sys.argv.index("--")
    cand = sys.argv[1]
    n_maps = int(sys.argv[2]) if sep > 2 else 20
    workers = int(sys.argv[3]) if sep > 3 else 4
    opps = sys.argv[sep + 1:]
    maps = arena.make_maps(n_maps, seed=7)
    jobs, meta = [], []
    for o in opps:
        for n, edges, st in maps:
            jobs.append((cand, o, n, edges, st))
            meta.append((o, 0))
            jobs.append((o, cand, n, edges, st))
            meta.append((o, 1))
    with ProcessPoolExecutor(workers) as ex:
        res = list(ex.map(arena.run_game, jobs))
    per = {o: [] for o in opps}
    slow = 0.0
    for (o, seat), ((s0, s1), sl) in zip(meta, res):
        mine, theirs = (s0, s1) if seat == 0 else (s1, s0)
        per[o].append(mine - theirs)
        slow = max(slow, sl[seat])
    allv = []
    for o, d in per.items():
        allv += d
        w = sum(1 for x in d if x > 0) + 0.5 * sum(1 for x in d if x == 0)
        print(f"  vs {o:<28} {100 * w / len(d):5.1f}%  écart {statistics.mean(d):+5.1f}")
    w = sum(1 for x in allv if x > 0) + 0.5 * sum(1 for x in allv if x == 0)
    print(f"{cand}: TOTAL {100 * w / len(allv):.1f}% sur {len(allv)} parties, écart {statistics.mean(allv):+.1f}, "
          f"pire tour {slow:.0f}ms")


if __name__ == "__main__":
    main()
