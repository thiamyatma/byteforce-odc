"""Arène locale : python arena.py A.py B.py [n_games] [workers]

Chaque carte est jouée deux fois (sièges inversés) pour neutraliser l'avantage de position.
Cartes : maps_real.json (cartes serveur) + graphes aléatoires symétriques.
Les bots tournent en sous-processus avec le vrai protocole stdin/stdout.
"""

import json
import os
import random
import statistics
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import sim

TURN_LIMIT_MS = 50


def run_game(args):
    bot_a, bot_b, n, edges, starts = args
    g = sim.Game(n, edges, starts)
    procs = [subprocess.Popen([os.path.abspath(b)] if b.endswith(".exe") else [sys.executable, b], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, text=True, bufsize=1) for b in (bot_a, bot_b)]
    init = f"{n} {len(edges)}\n" + "".join(f"{a} {b}\n" for a, b in edges)
    for p in procs:
        p.stdin.write(init)
    slow = [0.0, 0.0]
    crashed = [False, False]
    try:
        while not g.over():
            acts = []
            for k, p in enumerate(procs):
                t0 = time.perf_counter()
                try:
                    p.stdin.write("".join(" ".join(map(str, row)) + "\n" for row in g.view(k)))
                    p.stdin.flush()
                    lines = [p.stdout.readline().strip() for _ in range(6)]
                    ts = [int(x) for x in lines[:5]]
                    sp = None if lines[5] == "NONE" else int(lines[5])
                except Exception:
                    crashed[k] = True
                    ts, sp = [], None
                if g.turn > 0:  # le tour 1 a droit à 1000 ms
                    slow[k] = max(slow[k], (time.perf_counter() - t0) * 1000)
                acts.append((ts, sp))
            if any(crashed):
                break
            g.step(acts)
    finally:
        for p in procs:
            p.kill()
    s = g.score()
    if crashed[0] and not crashed[1]:
        s = (-1, s[1])
    if crashed[1] and not crashed[0]:
        s = (s[0], -1)
    return s, slow


def make_maps(count, seed=1):
    rng = random.Random(seed)
    maps = [(m["n"], [tuple(e) for e in m["edges"]], tuple(m["starts"]))
            for m in json.load(open("maps_real.json"))]
    while len(maps) < count:
        maps.append(sim.random_graph(rng))
    return maps[:count]


def main():
    a, b = sys.argv[1], sys.argv[2]
    count = int(sys.argv[3]) if len(sys.argv) > 3 else 20
    workers = int(sys.argv[4]) if len(sys.argv) > 4 else 6
    maps = make_maps(count)
    jobs = []
    for n, edges, (s0, s1) in maps:
        jobs.append((a, b, n, edges, (s0, s1)))
        jobs.append((b, a, n, edges, (s0, s1)))
    with ProcessPoolExecutor(workers) as ex:
        res = list(ex.map(run_game, jobs))
    w = d = l = 0
    diffs = []
    slow = [0.0, 0.0]
    for i, ((s0, s1), sl) in enumerate(res):
        mine, theirs = (s0, s1) if i % 2 == 0 else (s1, s0)
        sa, sb = (sl[0], sl[1]) if i % 2 == 0 else (sl[1], sl[0])
        slow = [max(slow[0], sa), max(slow[1], sb)]
        diffs.append(mine - theirs)
        if mine > theirs:
            w += 1
        elif mine == theirs:
            d += 1
        else:
            l += 1
    n = len(res)
    sd = statistics.stdev(diffs) if n > 1 else 0
    print(f"{a} vs {b}: parties={n} V={w} N={d} D={l} taux={100 * (w + d / 2) / n:.0f}% "
          f"écart={statistics.mean(diffs):+.1f}±{sd / n ** 0.5:.1f}(err) pire_tour A={slow[0]:.0f}ms B={slow[1]:.0f}ms")


if __name__ == "__main__":
    main()
