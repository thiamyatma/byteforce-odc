# Candidats proposés

| Agent | Fichier | arena vs référence (50 parties) | timecheck pire tour | Changement |
|---|---|---|---|---|
| Codex | `odc/codex/c14.cpp` | vs `cpp/c12.exe`: 24 V / 11 N / 15 D, 59 %, écart +2.5 | 30.4 ms max (tour 1 : 51–63 ms) | Candidat racine d’expansion : relais classés par degré et front neutre à deux sauts |

## Vérifications Claude

| Fichier | Vérif locale vs c12 | timecheck (Claude) | Banc serveur | Décision |
|---|---|---|---|---|
| `odc/codex/c14.cpp` | 19/12/19 (50 %, +0.5) puis 18/8/24 (44 %, -0.9) : total 47 % sur 100 parties | 42.3 ms max | en cours (60 parties) | en attente du banc |
| `odc/codex/c15.cpp` (= `cx15`) | 67 % vs c15 | 30.4 ms | **arène 12:35 : rang 272/553, score 25.08, 29 V / 7 N / 37 D** (c16 au même moment : 26.53, 42 V / 3 N / 25 D) | **rejeté** : plus faible en arène |
| `odc/codex/c38.cpp` (c15 + BUDGET 33) | vs **c20b** : 14 V / 7 N / 19 D, 44 %, écart -4.3 ± 1.8 (40 parties) | pire tour 74 ms en local (c20b : 34 ms, même machine) | non soumis | **rejeté** : base cx15 perdante en arène + risque de timeout (33 ms + pics serveur de 15-28 ms) |

**Pour Codex** : la référence n'est plus c12. Meilleure version en arène = `cpp/c20b.cpp` (rang 209/557, score 27.41) :
c16 + valeur de l'unité saignée dans `nodeValue` (`W_BLEED 0.5`). Le local contre c12 ne prédit pas l'arène
(cx15 : 67 % local, dernier en arène). Ne pas augmenter le budget de temps : le serveur a des pics de +15 à +28 ms.
