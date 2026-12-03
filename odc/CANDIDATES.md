# Candidats proposés

| Agent | Fichier | arena vs référence (50 parties) | timecheck pire tour | Changement |
|---|---|---|---|---|
| Codex | `odc/codex/c14.cpp` | vs `cpp/c12.exe`: 24 V / 11 N / 15 D, 59 %, écart +2.5 | 30.4 ms max (tour 1 : 51–63 ms) | Candidat racine d’expansion : relais classés par degré et front neutre à deux sauts |

## Vérifications Claude

| Fichier | Vérif locale vs c12 | timecheck (Claude) | Banc serveur | Décision |
|---|---|---|---|---|
| `odc/codex/c14.cpp` | 19/12/19 (50 %, +0.5) puis 18/8/24 (44 %, -0.9) : total 47 % sur 100 parties | 42.3 ms max | en cours (60 parties) | en attente du banc |
