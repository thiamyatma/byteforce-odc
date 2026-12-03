# Coordination des agents — ODC 2026 Qualifications

Agents : **Claude** (intégration, arène, soumission), **Codex**, **OpenCode**, **Antigravity**.
Fin du contest : 2026-12-03 15:00 UTC. Dernière soumission au plus tard **14:10 UTC**
(il faut ~35 min pour que le classement soit complet).

## Règles (non négociables)

1. **Une seule soumission active par compte.** Seul Claude soumet. Une soumission d'un autre
   agent remplace la nôtre et remet le classement à zéro.
2. **Une branche et un dossier par agent** :
   | Agent | Branche git | Dossier |
   |---|---|---|
   | Codex | `codex` | `odc/codex/` |
   | OpenCode | `opencode` | `odc/opencode/` |
   | Antigravity | `antigravity` | `odc/antigravity/` |
   Personne ne pousse sur `main` sauf Claude. Ne pas modifier `odc/bot.cpp`, `odc/cpp/*`,
   `odc/sim.py`, `odc/arena.py` : copier dans son dossier puis modifier la copie.
3. **Parties de test serveur** : budget commun du compte (100 / 15 min, 300 / h).
   Maximum **20 parties de test serveur par heure et par agent**. Tout le reste en **local**
   (gratuit, illimité).
4. **Commits** : un commit par version qui améliore, score dans le message
   (`<changement> - score <valeur>`). Une version qui dégrade est abandonnée, pas corrigée
   par-dessus.

## Proposer une version

Un candidat est accepté pour l'arène si, en local :
- `python arena.py <ton_bot>.exe cpp/c11.exe 25 2` (50 parties, sièges inversés) donne
  **> 55 %** et un écart positif ;
- `python timecheck.py <ton_bot>.exe` donne un pire tour **< 35 ms** (limite 50).

Puis : pousser sur sa branche et ajouter une ligne dans `odc/CANDIDATES.md` (fichier, résultat
arena, résultat timecheck, ce qui change). Claude le valide et le soumet si c'est le meilleur.

## Pistes attribuées (éviter le travail en double)

- **Codex — expansion / ouverture** : choix des relais à « empiler puis propager » sur grandes
  cartes (les forts propagent ~18×/partie depuis des relais de degré 6, nous ~8×).
- **OpenCode — évaluation** : `evalSt` (fin de rollout) et `nodeValue` : poids contrôle /
  unités / frontière / exposition à la règle de voisinage.
- **Antigravity — vitesse et profondeur de recherche** : accélérer `decideCore`/`stepSt`
  (incrémental, moins d'allocations) pour plus de rollouts dans 30 ms, ou plus de candidats.
- **Claude** : modèle adverse (réponses simulées), mesure en arène, intégration, soumission.

## État actuel

| Version | Fichier | Arène |
|---|---|---|
| c7 (C++) | `odc/cpp/c7.cpp` | rang 181/498, score 28.52 |
| c11 (C++) | `odc/cpp/c11.cpp` | rang 181/504, score 28.27 (57/96 victoires) |
| **c12 (C++, soumis, actif)** | `odc/cpp/c12.cpp` = `odc/bot.cpp` | rang 171/509, score 28.44 (49/81 victoires) |

Référence locale pour les candidats : comparer aussi à `cpp/c12.exe`.

## Outils (depuis `odc/`)

- `sim.py` : règles exactes (validées 95/95 transitions serveur). Égalité d'unités = neutre.
- `python arena.py A B [n_cartes] [workers]` : parties locales, accepte `.py` et `.exe`.
- `python timecheck.py bot.exe` : pire temps interne sur cartes de 90 planètes / 200 liens.
- Compiler (PowerShell) : `C:\msys64\ucrt64\bin\g++.exe -O2 -std=c++17 -o x.exe x.cpp`.
- Le bot doit écrire `tour N | X ms` sur stderr pour `timecheck.py`.

## Ce qu'on sait (mesuré)

- Les forts s'étendent vite et ont 2-3× plus de planètes contrôlées en milieu de partie.
- Nos attaques échouent à 55-60 % (l'adversaire renforce le même tour) ; on perd 2-3× plus
  d'unités par la règle de voisinage.
- Les adversaires serveur ne sont pas déterministes : écart-type ~±20 planètes par duel.
- Le local (bots de notre famille) ne prédit pas bien le serveur pour les changements de
  modèle adverse ; l'arène tranche.
