"""Benchmark : python bench.py BOT.py [n_seeds] [rangs...]

Joue BOT.py contre les joueurs des rangs donnés (défaut : 1 5 15 40 80 120),
sur n_seeds seeds fixes chacun. Affiche victoires / nuls / défaites.
Respecte une partie de test à la fois (l'API l'impose).
"""

import json
import os
import re
import sys
import time
import urllib.request

API = "https://www.codingame.com/api/v1"
CH = "odc-2026-qualifications-moj684"
TOKEN = open(os.path.expanduser("~/.config/codingame/token")).read().strip()
SEEDS = [11, 22, 33, 44, 55, 66, 77, 88]


def call(method, path, body=None):
    req = urllib.request.Request(
        API + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"})
    for _ in range(5):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.status, r.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            txt = e.read().decode("utf-8")
            if e.code in (429, 409):
                wait = int(e.headers.get("Retry-After") or 10)
                time.sleep(min(wait, 60))
                continue
            return e.code, txt
    return 0, "abandon"


def play(code, opp, seed):
    st, txt = call("POST", f"/challenges/{CH}/test-games?wait=30",
                   {"language": "Python3", "code": code, "opponents": [opp],
                    "game_options": f"seed={seed}"})
    d = json.loads(txt)
    while not d.get("log") and d.get("test_game_id") and d.get("status") not in ("failed",):
        st, txt = call("GET", f"/test-games/{d['test_game_id']}?wait=30&format=json")
        d = json.loads(txt)
    log = d.get("log") or ""
    sc = re.search(r"scores: 0=(-?\d+) 1=(-?\d+)", log)
    if not sc:
        return "?", log[:200] or txt[:200]
    a, b = int(sc.group(1)), int(sc.group(2))
    errors = log.count("\n  error:")
    slow = max([float(x) for x in re.findall(r"\| ([\d.]+) ms", log)] or [0])
    res = "W" if a > b else "D" if a == b else "L"
    return res, f"{a}-{b} err={errors} max={slow:.0f}ms"


def main():
    bot = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    ranks = [int(x) for x in sys.argv[3:]] or [1, 5, 15, 40, 80, 120]
    code = open(bot, encoding="utf-8").read()
    opps = json.load(open("opponents.json", encoding="utf-8"))["opponents"]
    by_rank = {o["rank"]: o for o in opps}
    tot = {"W": 0, "D": 0, "L": 0, "?": 0}
    for rk in ranks:
        o = by_rank.get(rk)
        if not o:
            continue
        line = []
        for seed in SEEDS[:n]:
            res, info = play(code, o["agent_id"], seed)
            tot[res] += 1
            line.append(f"{res}({info})")
        print(f"#{rk:<4} {o['nickname'][:16]:<16} " + "  ".join(line), flush=True)
    print(f"{bot}: W={tot['W']} D={tot['D']} L={tot['L']} ?={tot['?']}")


if __name__ == "__main__":
    main()
