---
name: algo-playbook
description: Choisir et écrire le bon algorithme pour un jeu de bot ou un problème d'optimisation en temps limité — plus courts chemins, recherche, heuristiques gloutonnes, beam search, simulation. Utiliser quand il faut décider quel algorithme appliquer à un énoncé, ou retrouver une implémentation Python fiable sous pression. Ne pas utiliser pour choisir une architecture logicielle ou une base de données.
---

# Choisir l'algorithme — aide-mémoire de compétition

## L'arbre de décision

Lire l'énoncé, puis répondre dans l'ordre :

```
Le jeu se joue sur une grille / un graphe ?
├── Oui : il faut aller d'un point à un autre ?
│   ├── Toutes les arêtes au même coût ......... BFS
│   ├── Coûts différents, positifs .............. Dijkstra (heapq)
│   ├── Besoin d'un seul chemin, grille large ... A* (heuristique = distance à vol d'oiseau)
│   └── Distances de TOUS vers TOUS, n < 400 .... Floyd-Warshall
└── Non : c'est un choix d'actions par tour ?
    ├── Adversaire direct, peu d'actions ........ Minimax + élagage (si déjà maîtrisé)
    ├── Une seule action à choisir ............... Glouton scoré (DÉFAUT)
    ├── Séquence d'actions, jeu simulable ........ Beam search
    └── Jeu complexe, simulation rapide .......... MCTS (dernier recours, coûteux à écrire)
```

**Par défaut, en compétition d'une journée : glouton scoré.** C'est l'algorithme avec
le meilleur rapport résultat / temps d'écriture / risque de bug. On n'en sort que si
l'énoncé l'impose clairement.

## Le glouton scoré — le vrai cheval de bataille

```python
def decide(state):
    best, best_v = FALLBACK, float("-inf")
    for action in legal_actions(state):
        v = score(state, action)
        if v > best_v:
            best, best_v = action, v
    return best
```

Tout se joue dans `score`. L'écrire comme une **somme de termes nommés et pondérés** :

```python
def score(state, action):
    return (  W_GAIN   * gain_immediat(state, action)
            - W_RISQUE * exposition(state, action)
            + W_POS    * qualite_position(state, action))
```

Pourquoi cette forme : on règle **un poids à la fois**, on mesure l'effet sur le
classement, on garde ou on annule. Un `score` écrit en un bloc de `if` imbriqués est
impossible à régler sous pression.

Méthode de réglage : changer un seul poids, d'un facteur 2 (pas de 10 %), rejouer
contre le même adversaire, comparer. Noter chaque essai dans un fichier.

## Beam search — quand une séquence vaut mieux qu'un coup

À utiliser seulement si simuler un coup est **rapide et exact**.

```python
def beam_search(state, depth, width):
    beam = [(0.0, state, None)]            # (score, état, première action)
    for _ in range(depth):
        nxt = []
        for sc, st, first in beam:
            for a in legal_actions(st):
                st2 = simulate(st, a)      # DOIT être une copie, jamais en place
                nxt.append((sc + evaluate(st2), st2, first or a))
        nxt.sort(key=lambda x: -x[0])
        beam = nxt[:width]                 # on ne garde que les meilleurs
    return beam[0][2]
```

Piège n°1 : `simulate` qui modifie l'état au lieu d'en rendre une copie. Tout le reste
devient faux en silence.
Piège n°2 : `width` et `depth` fixés en dur. Les piloter par le budget de temps
(voir `python-perf`, motif « anytime »).

## Les implémentations à ne pas réinventer sous pression

BFS sur grille :

```python
from collections import deque

def bfs(grid, w, h, start):
    dist = [-1] * (w * h)
    dist[start] = 0
    q = deque([start])
    while q:
        cur = q.popleft()
        x, y = cur % w, cur // w
        for nx, ny in ((x+1, y), (x-1, y), (x, y+1), (x, y-1)):
            if 0 <= nx < w and 0 <= ny < h:
                nxt = ny * w + nx
                if dist[nxt] == -1 and grid[nxt] != WALL:
                    dist[nxt] = dist[cur] + 1
                    q.append(nxt)
    return dist
```

Dijkstra :

```python
import heapq

def dijkstra(adj, src, n):
    dist = [float("inf")] * n
    dist[src] = 0
    pq = [(0, src)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist[u]:
            continue                    # entrée périmée : indispensable
        for v, w in adj[u]:
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                heapq.heappush(pq, (nd, v))
    return dist
```

## Complexités à connaître de tête

Avec ~50 ms par tour en Python, l'ordre de grandeur tenable est d'environ 10⁵ à 10⁶
opérations élémentaires par tour (à vérifier en mesurant, jamais à supposer).

| n | Ce qui passe |
|---|---|
| ≤ 20 | tout, y compris 2ⁿ |
| ≤ 500 | O(n²) |
| ≤ 5 000 | O(n log n), O(n √n) |
| ≤ 100 000 | O(n log n) seulement |
| ≥ 10⁶ | O(n) ou O(log n), et code dégraissé |

## Erreurs classiques qui font perdre

- Dijkstra sans le test d'entrée périmée (`if d > dist[u]: continue`)
- BFS avec `list.pop(0)` au lieu de `deque.popleft()` → O(n) par retrait
- Marquer « visité » au moment du retrait de la file au lieu de l'insertion → explosion
- Simulation qui modifie l'état partagé au lieu d'une copie
- Comparer deux versions du bot sur des parties différentes : rejouer les mêmes
