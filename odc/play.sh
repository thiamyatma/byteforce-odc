#!/usr/bin/env bash
# Parties de test ODC. Usage : odc/play.sh [-o opponent] [seed ...]
# opponent : default (boss), me, ou agent_id. Sans seed : carte aléatoire.
cd "$(dirname "$0")" || exit 1
API=https://www.codingame.com/api/v1
CH=odc-2026-qualifications-moj684
cg() { curl -s -H "Authorization: Bearer $(cat ~/.config/codingame/token)" "$@"; }
OPP=default
if [ "$1" = "-o" ]; then OPP=$2; shift 2; fi
mkdir -p logs
seeds=("$@"); [ ${#seeds[@]} -eq 0 ] && seeds=("")
for seed in "${seeds[@]}"; do
  python -c '
import json, sys
seed, opp = sys.argv[1], sys.argv[2]
body = {"language": "Python3", "code": open("bot.py", encoding="utf-8").read(),
        "opponents": [int(opp) if opp.isdigit() else opp]}
if seed:
    body["game_options"] = "seed=" + seed
print(json.dumps(body))' "$seed" "$OPP" \
    | cg -X POST "$API/challenges/$CH/test-games?wait=30" -H 'Content-Type: application/json' --data-binary @- \
    > logs/last.json
  python - <<'EOF'
import json, re, shutil
d = json.load(open("logs/last.json", encoding="utf-8"))
log = d.get("log")
if not log:
    print("PAS DE LOG:", json.dumps(d)[:400]); raise SystemExit
m = re.search(r"seed=(-?\d+)", log)
seed = m.group(1) if m else "x"
score = re.search(r"scores: (.*)", log)
rank = re.search(r"ranking.*: (.*)", log)
errors = log.count("\n  error:")
res = "WIN " if rank and rank.group(1).startswith("0") else "LOSS"
if rank and score and len(set(score.group(1).split("=")[1:])) == 1:
    res = "DRAW"
print(f"{res} seed={seed} scores=[{score.group(1) if score else '?'}] erreurs={errors}")
shutil.copy("logs/last.json", f"logs/{seed}.json")
EOF
done
