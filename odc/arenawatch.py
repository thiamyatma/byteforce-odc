"""Attend la fin du classement de la soumission active, puis bilan des parties d'arène.
    python arenawatch.py <label>   -> logs/<label>/<game>.txt"""
import json, os, re, sys, time, urllib.request
API = "https://www.codingame.com/api/v1"; CH = "odc-2026-qualifications-moj684"
tok = open(os.path.expanduser("~/.config/codingame/token")).read().strip()
label = sys.argv[1]; os.makedirs(f"logs/{label}", exist_ok=True)
def get(p, raw=False):
    r = urllib.request.urlopen(urllib.request.Request(API + p, headers={"Authorization": "Bearer " + tok}))
    return r.read().decode() if raw else json.load(r)
time.sleep(90)
while get(f"/challenges/{CH}/progress").get("percentage", 0) < 100: time.sleep(30)
d = get(f"/challenges/{CH}/progress")
games = []; url = f"/challenges/{CH}/battles"
for _ in range(8):
    b = get(url); games += [x for x in b["battles"] if x.get("done")]
    if not b.get("next_before"): break
    url = f"/challenges/{CH}/battles?before={b['next_before']}"
W = L = D = TO = 0; slow = []
for x in games:
    p = f"logs/{label}/{x['game_id']}.txt"
    if not os.path.exists(p):
        open(p, "w", encoding="utf-8").write(get(f"/games/{x['game_id']}", True)); time.sleep(0.55)
    log = open(p, encoding="utf-8").read()
    m_me = re.search(r"^  (\d) .*\(me", log, re.M)
    if not m_me: continue  # log incomplet ou page d'erreur
    me = int(m_me.group(1))
    s = dict(kv.split('=') for kv in re.search(r"scores: (.*)", log).group(1).split())
    m, o = int(s[str(me)]), int(s[str(1 - me)])
    W += m > o; L += m < o; D += m == o
    if re.search(rf"\${me}: timeout", log): TO += 1
    slow += [float(t) for n, t in re.findall(r"tour (\d+) \| ([0-9.]+) ms", log) if n != "1"]
slow.sort()
print(f"{label} final: rang {d.get('rank')}/{d.get('total')} score {d.get('score')} | {len(games)} parties V{W} N{D} D{L} | timeouts {TO} | tours >45 ms: {sum(t > 45 for t in slow)} / {len(slow)}")
