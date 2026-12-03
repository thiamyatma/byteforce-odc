"""Analyse appariée d'une campagne bench.py.

    python pairs.py bench_tol.jsonl [référence]

Pour chaque variante vs la référence (défaut : v1_stable.py), sur les seuls
duels (adversaire, seed) joués par les deux :
  - gagne_seule : la variante gagne, la référence perd (ou nul) ;
  - perd_seule  : l'inverse ;
  - écart de planètes (moi - adv) : moyenne et écart-type de la différence
    variante - référence par duel.
"""

import json
import os
import statistics
import sys

rows = [json.loads(line) for line in open(sys.argv[1], encoding="utf-8")]
ref = sys.argv[2] if len(sys.argv) > 2 else "v1_stable.py"
by = {}
for r in rows:
    if r["res"] == "?":
        continue
    by.setdefault(os.path.basename(r["bot"]), {})[(r["agent_id"], r["seed"])] = r

PTS = {"W": 1.0, "D": 0.5, "L": 0.0}
base = by[ref]
print(f"référence : {ref} — {len(base)} duels")
for bot, res in by.items():
    keys = sorted(set(res) & set(base))
    n = len(keys)
    if not n:
        continue
    win_only = sum(1 for k in keys if PTS[res[k]["res"]] > PTS[base[k]["res"]])
    lose_only = sum(1 for k in keys if PTS[res[k]["res"]] < PTS[base[k]["res"]])
    wins = sum(PTS[res[k]["res"]] for k in keys)
    d = [(res[k]["me"] - res[k]["opp"]) - (base[k]["me"] - base[k]["opp"]) for k in keys]
    own = [res[k]["me"] - res[k]["opp"] for k in keys]
    sd = statistics.stdev(d) if n > 1 else 0.0
    sd_own = statistics.stdev(own) if n > 1 else 0.0
    err = sum(res[k].get("errors", 0) for k in keys)
    mx = max(res[k].get("max_ms", 0) for k in keys)
    print(f"{bot:<18} n={n:<3} victoires={wins:.1f} ({100 * wins / n:.0f}%) | "
          f"gagne seule={win_only:<2} perd seule={lose_only:<2} | "
          f"écart planètes {statistics.mean(own):+.1f} ± {sd_own:.1f} | "
          f"vs réf {statistics.mean(d):+.1f} ± {sd:.1f} | erreurs={err} max={mx:.0f}ms")
