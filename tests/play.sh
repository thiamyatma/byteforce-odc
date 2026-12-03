#!/usr/bin/env bash
# Lance des parties de test contre le boss. Usage : tests/play.sh [seed ...]
# Sans seed : une partie sur carte aléatoire.
cd "$(dirname "$0")/.." || exit 1
API=https://www.codingame.com/api/v1
cg() { curl -s -H "Authorization: Bearer $(cat ~/.config/codingame/token)" "$@"; }
mkdir -p tests/logs
seeds=("$@"); [ ${#seeds[@]} -eq 0 ] && seeds=("")
for seed in "${seeds[@]}"; do
  python -c '
import json, sys
seed = sys.argv[1]
body = {"language": "Python3", "code": open("bot.py", encoding="utf-8").read(), "opponents": ["boss"]}
if seed:
    body["game_options"] = "seed=" + seed
print(json.dumps(body))' "$seed" \
    | cg -X POST "$API/puzzles/mad-pod-racing/test-games?wait=30" -H 'Content-Type: application/json' --data-binary @- \
    > tests/logs/last.json
  python -c '
import json, re, shutil
d = json.load(open("tests/logs/last.json", encoding="utf-8"))
log = d.get("log")
if not log:
    print("PAS DE LOG:", json.dumps(d)[:400]); raise SystemExit
seed = re.search(r"seed=(\d+)", log).group(1)
rank = re.search(r"ranking.*: (.*)", log).group(1)
me_frames = len(re.findall(r"^frame \d+ agent 0", log, re.M))
res = "WIN " if rank.startswith("0") else "LOSS"
errors = log.count("\n  error:")
print(f"{res} seed={seed} tours={me_frames} erreurs={errors}")
shutil.copy("tests/logs/last.json", f"tests/logs/{seed}.json")'
done
