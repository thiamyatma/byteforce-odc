"""Pire temps interne (stderr '| X ms') d'un bot C++ sur des cartes de 90 planètes / 200 liens."""
import os, random, re, subprocess, sys
import sim

def run(bot, opp, seed):
    rng = random.Random(seed)
    n, edges, st = sim.random_graph(rng, 90)
    es = set(edges)
    while len(es) < 200:
        a, b = rng.randrange(n), rng.randrange(n)
        if a != b:
            es.add((min(a, b), max(a, b)))
    edges = sorted(es)
    g = sim.Game(n, edges, st)
    p = subprocess.Popen([os.path.abspath(bot)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    q = subprocess.Popen([os.path.abspath(opp)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    init = f"{n} {len(edges)}\n" + "".join(f"{a} {b}\n" for a, b in edges)
    p.stdin.write(init); q.stdin.write(init)
    while not g.over():
        acts = []
        for k, pr in enumerate((p, q)):
            pr.stdin.write("".join(" ".join(map(str, r)) + "\n" for r in g.view(k))); pr.stdin.flush()
            L = [pr.stdout.readline().strip() for _ in range(6)]
            acts.append(([int(x) for x in L[:5]], None if L[5] == 'NONE' else int(L[5])))
        g.step(acts)
    p.stdin.close(); err = p.stderr.read(); q.kill()
    ms = [float(x) for x in re.findall(r"\| ([\d.]+) ms", err)]
    return max(ms[1:]), ms[0], g.score()

for bot in sys.argv[1:]:
    for seed in (3, 9, 21):
        mx, t1, sc = run(bot, "cpp/c5.exe", seed)
        print(f"{bot} seed={seed} max interne {mx:.1f} ms | tour1 {t1:.0f} ms | score {sc}")
