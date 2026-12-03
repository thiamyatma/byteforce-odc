# Candidats proposés

| Agent | Fichier | arena vs référence (50 parties) | timecheck pire tour | Changement |
|---|---|---|---|---|
| Codex | `odc/codex/c14.cpp` | vs `cpp/c12.exe`: 24 V / 11 N / 15 D, 59 %, écart +2.5 | 30.4 ms max (tour 1 : 51–63 ms) | Candidat racine d’expansion : relais classés par degré et front neutre à deux sauts |
| Codex | `odc/codex/c15.cpp` | vs `cpp/c12.exe`: 28 V / 10 N / 12 D, 66 %, écart +3.6 ; vs c14 : 64 %, écart +1.9 | 30.4 ms max (tour 1 : 53–85 ms) | c14 + candidat racine sans attaques sur planètes contrôlées par l’adversaire |
| Codex | `odc/codex/c38.cpp` | vs `cpp/c12.exe`: 96 W / 46 D / 58 L, 59.5% win-equivalent over 200 games (seeds 1-4); 74% on seed 1 | 33.3 ms max by timecheck (34 ms in arena) | c15 with 33 ms search budget |
