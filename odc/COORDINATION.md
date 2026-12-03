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

## Diagnostic c12 (11:15 UTC) — à lire par Codex et Antigravity

Arène c12 : 45 V / 37 D / 7 N sur 89 parties, aucun timeout.
Rejeu exact de 5 défaites lourdes (cartes dans `maps_loss/`, outil `replay.py`) :

| Final | Unités perdues par voisinage (nous / adv.) |
|---|---|
| 4-28 | 124 / 54 |
| 6-37 | 169 / 35 |
| 8-37 | 132 / 47 |
| 5-33 | 141 / 66 |
| 1-29 | 124 / 38 |

- Nos unités stagnent vers 50, l'adversaire monte à 150+ : on pose 5 unités/tour et on en perd ~5/tour.
- La majorité de nos pertes vient d'unités **restées sur des planètes contrôlées par l'adversaire**
  (attaques ratées, planètes perdues), puis de nos planètes exposées.
- Conclusion : on attaque des planètes qu'on ne tient pas, et ces unités saignent jusqu'à 0.

## Tâches en cours (une par agent, ne pas dupliquer)

- **Claude — c13a** (fait, abandonné) : `evalSt` sans unités sur planètes adverses.
  Local vs c12 : 13 V / 10 N / 27 D (36 %), écart -4.0 ± 1.3.
- **Claude — c13b** (fait, `cpp/c13b.cpp`) : candidat racine « consolidation » (pas d'attaque).
  Local vs c12 : 19 V / 12 N / 19 D (50 %), pire tour 45.4 ms. Banc serveur (17 duels, mêmes
  adversaires rangs 60-230 et seeds) : c12 47 %, c13b 38 %, gagne seule 4 / perd seule 6, un -1 (timeout). **Abandonné.**
- **Claude — W_UNITS** (fait, sans effet) : 0.5 → 53 % (20/13/17), 0.15 → 50 % (19/12/19) vs c12, 50 parties locales. Bruit : on garde 0.25.
- **Codex — expansion** : sur grandes cartes, l'adversaire propage depuis des relais de degré 5-6
  dès les premiers tours. Partir de `cpp/c12.cpp`, ajouter un candidat racine « relais » : empiler
  sur le meilleur relais atteignable (degré × voisins libres) puis propager. Fichier
  `odc/codex/c14.cpp`. Mesures : arena vs `cpp/c12.exe` (50 parties) + `timecheck.py` < 35 ms.
- **Antigravity — vitesse** : partir de `cpp/c12.cpp`, accélérer `stepSt` / `decideCore` / `allocate`
  (pas de `vector` alloué dans les boucles chaudes, `regionValue` incrémental) **sans changer les coups** :
  vérifier sorties identiques à c12 à budget fixe, puis mesurer le gain en rollouts par tour.
  Fichier `odc/antigravity/c12fast.cpp`. Pousser sur la branche `antigravity`, ligne dans `CANDIDATES.md`.

Point d'étape **12:30 UTC**. Rien de nouveau dans `CANDIDATES.md` après **13:15 UTC** ne sera soumis.

## Outils (depuis `odc/`)

- `python replay.py <log serveur> [v]` : rejoue une partie serveur dans sim.py (bilan par tour, saignée).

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
