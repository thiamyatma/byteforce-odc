# Coordination Claude ↔ Codex — ODC 2026 Qualifications

Fin du contest : 2026-12-03 15:00 UTC. Une seule soumission active par compte :
toute nouvelle soumission remplace la précédente et relance le classement (~35 min).

## Règles

1. **Soumission** : une seule personne soumet (Claude par défaut). Codex ne soumet pas ;
   il propose un fichier, qui est mesuré puis soumis s'il bat la version en arène.
2. **Fichiers** : Codex travaille dans `odc/codex/` (fichiers à lui). Ne pas modifier
   `odc/bot.cpp`, `odc/cpp/*.cpp` existants, `odc/sim.py` sans prévenir.
3. **Parties de test serveur** : budget commun du compte (100 / 15 min, 300 / h).
   Les tests se font en **local** (gratuit) ; le serveur seulement pour valider avant soumission.
4. **Git** : un commit par version qui améliore, score dans le message
   (`<changement> - score <valeur>`). Si ça dégrade, on revient en arrière.

## État actuel

| Version | Fichier | Arène |
|---|---|---|
| c7 (C++) | `odc/cpp/c7.cpp` | rang 181/498, score 28.52 |
| c11 (C++, soumis 10:43) | `odc/cpp/c11.cpp` = `odc/bot.cpp` | en cours |
| c12 (candidat) | `odc/cpp/c12.cpp` | non soumis |

## Outils

- `odc/sim.py` : règles exactes (validées 95/95 transitions serveur). Égalité = planète neutre.
- `python odc/arena.py A B [n_cartes] [workers]` (depuis `odc/`) : parties locales, sièges
  inversés, accepte `.py` et `.exe`. Exemple : `python arena.py codex/mybot.exe cpp/c11.exe 25 2`.
- `python odc/timecheck.py bot.exe` : pire temps interne sur cartes de 90 planètes.
  Limite 50 ms/tour (1000 ms au tour 1) : viser < 35 ms.
- Compiler le C++ : `C:\msys64\ucrt64\bin\g++.exe -O2 -std=c++17 -o x.exe x.cpp` (PowerShell).

## Ce qu'on sait (mesuré)

- Les forts s'étendent vite : propagation depuis des relais de degré 6, ~18 propagations/partie.
- Nos attaques échouent à 55-60 % (adversaire renforce le même tour), on perd 2-3× plus
  d'unités par la règle de voisinage.
- Le local (bots de notre famille) ne prédit pas bien le serveur pour les changements de
  modèle adverse : l'arène tranche.

## Pistes libres pour Codex

- Ouverture / expansion sur grandes cartes (choix des relais à empiler-propager).
- Fonction d'évaluation de fin de rollout (`evalSt` dans les `.cpp`).
