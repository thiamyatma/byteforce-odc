"""Vérifie sim.py contre les rejeux (lignes STATE du stderr de v1_dump)."""

import sys

import analyze
import sim


def check(path, tie_keeps):
    sim.TIE_KEEPS = tie_keeps
    me, edges, states, my_out, op_out, _ = analyze.parse(path)
    n = len(states[0])
    starts = [None, None]
    for p in range(n):
        if states[0][p][0] == 5:
            starts[0] = p
        if states[0][p][2] == 5:
            starts[1] = p
    g = sim.Game(n, edges, starts)
    mism = 0
    first = None
    for t in range(len(states) - 1):
        st = states[t]
        # recaler l'état sur la vérité (on teste la transition d'un tour)
        for p in range(n):
            g.units[0][p], g.tol[0][p], g.units[1][p], g.tol[1][p] = st[p]
        if t == 0:
            g.ctrl = [-1] * n
        g.update_ctrl()

        def act(lines):
            ts = [int(x) for x in lines[:5]]
            sp = None if lines[5] == "NONE" else int(lines[5])
            return ts, sp

        g.step([act(my_out[t]), act(op_out[t])])
        nx = states[t + 1]
        got = [(g.units[0][p], g.tol[0][p], g.units[1][p], g.tol[1][p]) for p in range(n)]
        bad = [p for p in range(n) if got[p] != nx[p]]
        if bad:
            mism += 1
            if first is None:
                first = (t + 1, [(p, got[p], nx[p]) for p in bad[:4]])
    return len(states) - 1, mism, first


for path in sys.argv[1:]:
    for tk in (True, False):
        n, m, first = check(path, tk)
        print(f"{path} TIE_KEEPS={tk}: transitions {n}, fausses {m}, 1re {first}")
