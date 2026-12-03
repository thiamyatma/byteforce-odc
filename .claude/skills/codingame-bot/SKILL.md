---
name: codingame-bot
description: Écrire, tester et soumettre un bot CodinGame en Python dans une compétition chronométrée (ODC Champions, Spring/Fall Challenge, bot programming multi). Utiliser dès qu'il s'agit de lire un énoncé de jeu, bâtir la boucle de tour, déboguer un bot, respecter une limite de temps par tour, ou décider quoi soumettre. Ne pas utiliser pour du dev web ou des scripts hors compétition.
---

# Bot CodinGame — méthode de compétition

## Règle n°1 : un bot qui joue légalement bat un bot génial qui plante

Ordre non négociable : **bot valide → bot qui gagne parfois → bot optimisé**.
Tant que la V1 ne tourne pas de bout en bout sur le premier test, on n'écrit aucune heuristique.

## Phase 1 — Lire l'énoncé (ne jamais sauter)

Avant la moindre ligne de code, remplir ces six points par écrit :

1. **Entrée d'initialisation** : quelles lignes sont lues une seule fois, avant la boucle ?
2. **Entrée par tour** : quelles lignes, dans quel ordre, combien ?
3. **Sortie attendue** : combien de lignes par tour ? Quel format exact ? Les actions acceptées, mot pour mot.
4. **Condition de victoire** : qu'est-ce qui rapporte des points ? Qu'est-ce qui élimine ?
5. **Limites** : temps par tour, temps du premier tour (souvent plus long — le vérifier dans l'énoncé), taille des données.
6. **Pièges** : actions illégales, collisions, cas où ne rien faire est interdit.

Recopier le format d'entrée fourni par CodinGame tel quel : il est déjà donné dans le stub du langage choisi.

## Phase 2 — Le squelette

Toujours partir du stub généré par CodinGame, puis le réorganiser en cinq blocs séparés :

```
lecture init → lecture tour → état → décision → sortie
```

Le fichier `assets/bot_template.py` de ce skill contient ce squelette, avec chronomètre
par tour et logs `stderr` déjà en place. Le copier, remplacer les `TODO`, ne rien
réécrire de la plomberie.

Points de plomberie à ne jamais oublier :

- `print()` pour l'action du bot, **`print(..., file=sys.stderr)` pour tout débogage**.
  Un debug sur `stdout` = action illégale = partie perdue.
- Lire **toutes** les lignes d'un tour, même celles qu'on n'utilise pas encore.
  Une ligne non lue décale toute la suite de la partie.
- Un `try/except` autour du corps de la décision, avec une **action de repli** dans le
  `except`. Un bot qui joue mal reste en jeu ; un bot qui lève une exception est éliminé.

## Phase 3 — Stratégie, par paliers

Monter un palier à la fois, et seulement si le précédent est soumis et stable :

| Palier | Contenu | Quand s'arrêter là |
|---|---|---|
| 0 | Action valide fixe ou aléatoire | Jamais — c'est juste le test de plomberie |
| 1 | Glouton : scorer chaque action possible, jouer la meilleure | Souvent suffisant pour une bonne moitié du classement |
| 2 | Glouton + règles de situation (danger, priorité, cas limites) | Le meilleur rapport gain/temps en compétition d'une journée |
| 3 | Simulation à profondeur 1-2, ou beam search | Seulement si le jeu est simulable facilement et qu'il reste du temps |
| 4 | Minimax / MCTS | Seulement si l'équipe l'a déjà écrit avant le jour J |

**Le palier 1 bien réglé bat presque toujours un palier 3 bâclé.** En une journée,
viser palier 2, avec palier 3 en option si la V2 est soumise avant la mi-parcours.

Pour le choix de l'algorithme selon le type de jeu, voir le skill `algo-playbook`.

## Phase 4 — Tester en local

Le replay CodinGame est lent à relire. Pour itérer vite :

1. Copier l'entrée d'un tour réel depuis la console du jeu dans un fichier `tests/t1.txt`.
2. `python bot.py < tests/t1.txt` → vérifier que la sortie est une action légale.
3. Mesurer : le chronomètre du template affiche le temps du tour sur `stderr`.

`scripts/timeit_turn.py` rejoue un fichier d'entrée N fois et donne le temps médian et
le pire temps. **C'est le pire temps qui compte**, pas la moyenne : un seul tour trop
long et le bot est disqualifié de la partie.

## Phase 5 — Soumission

Checklist, à lire à voix haute avant chaque envoi :

- [ ] Aucun `print` de debug sur `stdout`
- [ ] Le bot tourne sur au moins trois adversaires différents sans crash
- [ ] Le pire temps de tour est **sous 50 % de la limite** (marge pour la machine du juge)
- [ ] La version précédente stable est sauvegardée dans un fichier à part (`v2_stable.py`)
- [ ] La soumission passe par la personne désignée responsable, pas n'importe qui

Règle de panique : si la nouvelle version perd contre l'ancienne, **on renvoie
l'ancienne** et on débogue à côté. On ne corrige jamais en direct la version soumise.

## Anti-patterns qui coûtent des places

- Réécrire l'architecture à mi-parcours parce qu'« on a une meilleure idée »
- Optimiser la vitesse avant d'avoir un bot qui gagne des parties
- Changer deux choses à la fois : on ne sait plus laquelle a aidé
- Croire le classement de la première heure : il bouge énormément
- Travailler à deux sur le même fichier sans se le dire
