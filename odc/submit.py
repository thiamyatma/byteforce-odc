"""Soumet un fichier C++ dans l'arène ODC (remplace la soumission active).
    python submit.py <fichier.cpp>"""
import json, os, sys, urllib.request
API = "https://www.codingame.com/api/v1"; CH = "odc-2026-qualifications-moj684"
tok = open(os.path.expanduser("~/.config/codingame/token")).read().strip()
body = {"language": "C++", "code": open(sys.argv[1], encoding="utf-8").read()}
r = urllib.request.Request(f"{API}/challenges/{CH}/submissions", data=json.dumps(body).encode(),
                           headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json"})
d = json.load(urllib.request.urlopen(r))
print(sys.argv[1], "->", {k: d.get(k) for k in ("submission_id", "status", "message") if k in d} or str(d)[:300])
