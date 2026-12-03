"""Benchmark à conditions identiques.

    python bench.py --panel panel.json --seeds 3 --out res.jsonl A.py B.py C.py

Chaque (adversaire, seed) est joué par TOUTES les variantes, l'une après l'autre :
même carte, même adversaire, même siège. Si un adversaire a resoumis (agent_id
refusé), la partie est marquée "?" pour toutes les variantes et exclue du total.

panel.json : liste figée [{"nickname": ..., "agent_id": ...}], créée par
    python bench.py --make-panel 40 90 120 160
"""

import argparse
import json
import os
import re
import time
import urllib.error
import urllib.request

API = "https://www.codingame.com/api/v1"
CH = "odc-2026-qualifications-moj684"
TOKEN = open(os.path.expanduser("~/.config/codingame/token")).read().strip()
SEEDS = [11, 22, 33, 44, 55, 66, 77, 121, 131, 141, 151, 161, 171]


def call(method, path, body=None):
    for _ in range(20):
        req = urllib.request.Request(
            API + path, method=method,
            data=json.dumps(body).encode() if body is not None else None,
            headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.status, json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            d = json.loads(e.read().decode("utf-8") or "{}")
            if e.code in (429, 409):
                wait = int(e.headers.get("Retry-After") or d.get("retry_after_seconds") or 15)
                print(f"  attente {wait}s ({d.get('title')})", flush=True)
                time.sleep(wait + 1)
                continue
            return e.code, d
    return 0, {"title": "abandon"}


def lang_of(path):
    return "C++" if path.endswith(".cpp") else "Python3"


def play(code, agent_id, seed, lang="Python3"):
    st, d = call("POST", f"/challenges/{CH}/test-games?wait=30",
                 {"language": lang, "code": code, "opponents": [agent_id],
                  "game_options": f"seed={seed}"})
    if st == 400:
        return None  # adversaire plus testable
    while not d.get("log") and d.get("test_game_id") and d.get("status") != "failed":
        st, d = call("GET", f"/test-games/{d['test_game_id']}?wait=30&format=json")
    log = d.get("log") or ""
    sc = re.search(r"scores: 0=(-?\d+) 1=(-?\d+)", log)
    if not sc:
        return {"res": "?", "info": str(d)[:200]}
    a, b = int(sc.group(1)), int(sc.group(2))
    times = [float(x) for x in re.findall(r"\| ([\d.]+) ms", log)]
    return {"res": "W" if a > b else "D" if a == b else "L", "me": a, "opp": b,
            "errors": log.count("\n  error:"), "max_ms": max(times or [0])}


def make_panel(ranks):
    st, d = call("GET", f"/challenges/{CH}/opponents")
    by_rank = {o["rank"]: o for o in d["opponents"]}
    panel = [{"nickname": by_rank[r]["nickname"], "agent_id": by_rank[r]["agent_id"], "rank": r}
             for r in ranks if r in by_rank]
    json.dump(panel, open("panel.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(panel)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--make-panel", nargs="+", type=int)
    ap.add_argument("--panel", default="panel.json")
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--seed-offset", type=int, default=0, help="sauter les N premières seeds")
    ap.add_argument("--out", default="bench_results.jsonl")
    ap.add_argument("bots", nargs="*")
    a = ap.parse_args()
    if a.make_panel:
        return make_panel(a.make_panel)

    panel = json.load(open(a.panel, encoding="utf-8"))
    codes = {b: open(b, encoding="utf-8").read() for b in a.bots}
    stats = {b: {"W": 0, "D": 0, "L": 0, "?": 0, "diff": 0, "n": 0} for b in a.bots}
    out = open(a.out, "a", encoding="utf-8")
    for opp in panel:
        for seed in SEEDS[a.seed_offset:a.seed_offset + a.seeds]:
            rows = {}
            for b in a.bots:
                r = play(codes[b], opp["agent_id"], seed, lang_of(b))
                if r is None:
                    break
                rows[b] = r
            if len(rows) < len(a.bots):  # adversaire disparu : exclu pour tous
                print(f"{opp['nickname']} seed={seed} : adversaire plus testable, exclu", flush=True)
                continue
            for b, r in rows.items():
                st = stats[b]
                st[r["res"]] += 1
                if r["res"] != "?":
                    st["n"] += 1
                    st["diff"] += r["me"] - r["opp"]
                out.write(json.dumps({"bot": b, "opp": opp["nickname"], "agent_id": opp["agent_id"],
                                      "seed": seed, **r}) + "\n")
            out.flush()
            print(f"{opp['nickname'][:14]:<14} s={seed:<3} " +
                  "  ".join(f"{os.path.basename(b)}:{r['res']}({r.get('me')}-{r.get('opp')})"
                            for b, r in rows.items()), flush=True)

    print("\n=== RÉSULTATS (mêmes adversaires, mêmes seeds) ===")
    for b, st in stats.items():
        n = st["n"]
        wr = 100 * (st["W"] + 0.5 * st["D"]) / n if n else 0
        print(f"{os.path.basename(b):<20} parties={n:<3} V={st['W']} N={st['D']} D={st['L']} "
              f"taux={wr:.0f}%  écart moyen={st['diff'] / n if n else 0:+.1f}  invalides={st['?']}")


if __name__ == "__main__":
    main()
