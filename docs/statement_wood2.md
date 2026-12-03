# Indice pour vous aider à démarrer: Algorithme en Pseudo Code

Un algorithme simple utilisant l'angle est celui-ci :

```
si nextCheckpointAngle > 90 or nextCheckpointAngle < -90 alors
    thurst = 0
sinon
    thurst = 100
fin si
afficher x y thurst
```

# Récapitulatif des nouveautés

Vous avez maintenant accès à la `distance` et à l'`angle` au prochain checkpoint.

![](https://static.codingame.com/servlet/fileservlet?id=4281167513014)

- La variable `nextCheckpointDist` donne la distance entre votre pod et le prochain checkpoint (point de passage).
- La variable `nextCheckpointAngle` donne la différence d'angle entre votre orientation et l'angle entre votre pod et le prochain checkpoint.

# Objectif

Gagner la course en terminant premier.

# Règles

Le circuit de la course est constitué de points de passage (checkpoints). Pour terminer un tour, votre véhicule (pod) doit passer à travers chaque point de passage **dans l'ordre** et revenir au point de départ. Le premier joueur à franchir le checkpoint de départ lors du dernier tour remporte la victoire.

Les caractéristiques des pods sont les suivantes :

- Pour franchir un checkpoint, le centre du pod doit se situer dans le rayon du checkpoint.
- Le pod est contrôlé en affichant les coordonnées du **point de destination**, suivit de la puissance de ses réacteurs. Les détails du protocole sont donnés plus bas.
- La puissance des réacteurs du pod est une valeur entière comprise entre `0` et `100`.

### Conditions de victoire

Être le premier à franchir tous les checkpoints avec votre pod

### Conditions de défaite

- Votre programme indique une action incorrecte.
- Votre programme dépasse les limites de temps.
- Votre pod n'a franchi son prochain checkpoint en l'espace de 100 tours.
- Votre adversaire gagne.

# Règles pour les experts

La partie se joue sur une carte de `16000` unités de large et `9000` de haut. Les coordonnées `X=0, Y=0` correspondent au pixel situé en haut à gauche.

Les caractéristiques des checkpoints sont les suivantes :

- Les checkpoints sont circulaires, avec un rayon de `600` unités.
- La disposition des checkpoints est choisie de manière aléatoire pour chaque course.

Les caractéristiques des pods sont les suivantes :

- Si aucun de vos pods ne réussit à franchir le checkpoint suivant en moins de `100` tours, vous êtes **éliminés** et vous perdez la partie.
- Les pods peuvent sortir de la zone de jeu et revenir : ils ne seront plus visibles à l'écran mais ils se comporteront normalement.

Note : si vous souhaitez afficher des informations supplémentaires sur le jeu, vous pouvez activer le mode debug en accédant au panneau de configuration (![](https://www.codingame.com/servlet/fileservlet?id=3463235186409)).

# Note

Votre programme doit, dans **une boucle infinie**, lire les données contextuelles de la partie et écrire sur la sortie standard les actions pour votre pod.

# Entrées du jeu

### Entrées pour un tour de jeu

Première ligne : 6 entiers `x` & `y` pour la position de votre pod. `nextCheckpointX` & `nextCheckpointY` pour les coordonnés du prochain checkpoint que votre pod doit atteindre. `nextCheckpointDist` pour la distance calculé entre votre pod et son prochain checkpoint, `nextCheckpointAngle` pour l'angle en degré entre l'orientation de votre pod et la direction que votre pod doit viser pour aller au prochain checkpoint (de -180 à 180).

Deuxième ligne: 2 entiers `opponentX` & `opponentY` pour la position du pod de votre adversaire.

### Sortie pour un tour de jeu

Une ligne : 2 entiers pour le point de destination du pod, suivis par `thrust`, la puissance à donner au pod.

### Contraintes

`0` ≤ `thrust` ≤ `100`
Temps de réponse premier tour ≤ 1000ms
Temps de réponse par tour ≤ 75ms