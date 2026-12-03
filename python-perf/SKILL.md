---
name: python-perf
description: Rendre du code Python rapide sous contrainte de temps stricte — boucle de jeu, concours d'algorithmique, traitement en masse. Utiliser quand un code Python dépasse une limite de temps, quand il faut choisir une structure de données pour la vitesse, ou avant d'optimiser quoi que ce soit (mesurer d'abord). Ne pas utiliser pour la perf web, SQL ou réseau.
---

# Optimiser Python sous contrainte de temps

## Règle n°1 : mesurer avant de toucher

Toute optimisation faite sans mesure est une supposition. Trois outils, dans cet ordre :

```bash
python -X importtime bot.py < test.txt    # coût de démarrage
python -m cProfile -s cumtime bot.py < test.txt | head -25   # où part le temps
```

Et en direct, dans la boucle : `time.perf_counter()` autour de la décision, résultat
sur `stderr`. C'est la seule mesure qui reflète les conditions réelles.

**Le pire temps compte, pas la moyenne.** Un tour sur cent qui dépasse = partie perdue.

## L'ordre des gains, du plus gros au plus petit

Ne jamais descendre d'un niveau tant que le précédent n'est pas épuisé.

### 1. Le bon algorithme (gain : ×10 à ×1000)

Passer de O(n²) à O(n log n) bat toute micro-optimisation. Si le code est lent avec
n = 1000, c'est presque toujours la complexité, pas Python. Voir `algo-playbook`.

### 2. La bonne structure de données (gain : ×10 à ×100)

| Besoin | À utiliser | À fuir |
|---|---|---|
| Test d'appartenance | `set` / `dict` — O(1) | `in` sur une `list` — O(n) |
| File (BFS) | `collections.deque` + `popleft()` | `list.pop(0)` — O(n) |
| File de priorité | `heapq` | trier la liste à chaque insertion |
| Comptage | `collections.Counter` | boucle avec `dict.get` |
| Grille fixe | liste plate `grid[y * w + x]` | liste de listes |
| Coordonnées | `tuple` (hachable, rapide) | objet ou `list` |

### 3. Sortir le travail de la boucle (gain : ×2 à ×10)

- Pré-calculer tout ce qui ne change pas : distances, voisins de chaque case, tables de
  lookup. Le calculer une fois à l'init, le lire ensuite.
- Mémoïser les fonctions pures : `@functools.lru_cache(maxsize=None)`.
- Ne pas recréer les mêmes objets à chaque tour : réutiliser les listes avec `.clear()`.

### 4. Les idiomes rapides (gain : ×1,2 à ×3)

- Les variables **locales** sont nettement plus rapides que les globales et les
  attributs : en début de fonction chaude, `append = result.append`, `d = self.data`.
- Les compréhensions de listes battent les boucles `for` avec `append`.
- `min()` / `max()` avec `key=` battent une boucle manuelle.
- Éviter les appels de fonction dans la boucle la plus interne : Python paie cher
  chaque appel. Inliner uniquement là, et seulement si le profil le désigne.
- Entrée massive : `sys.stdin.readline` ou `sys.stdin.buffer.read().split()` plutôt que
  `input()` répété.

### 5. Le dernier ressort

- `array` ou `bytearray` au lieu de `list` pour de grandes grilles numériques.
- NumPy **seulement** sur des opérations vectorisées massives ; sur de petites boucles,
  il est plus lent que du Python pur à cause du coût d'appel.
- `__slots__` sur les classes créées en très grand nombre.

## Le budget de temps, dans une boucle de jeu

Structurer la décision pour qu'elle **s'arrête d'elle-même** :

```python
DEADLINE = 0.040           # s, soit ~80 % d'une limite à 50 ms — à ajuster
t0 = time.perf_counter()
best = fallback
for candidate in candidates:
    if time.perf_counter() - t0 > DEADLINE:
        break              # on rend le meilleur trouvé jusqu'ici
    ...
```

C'est le motif « anytime » : le bot rend toujours une réponse, meilleure s'il a eu le
temps. Il transforme un dépassement fatal en légère perte de qualité.

## Ce qui ne marche pas

- Le multithreading : le GIL ne donne rien sur du calcul pur.
- Micro-optimiser du code qui ne représente pas 5 % du temps total.
- Remplacer du code clair par du code illisible pour 3 % — en compétition, le code
  illisible produit des bugs qui coûtent bien plus que 3 %.
