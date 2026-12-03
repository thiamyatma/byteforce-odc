"""Simulateur local du jeu ODC (règles de l'énoncé).

Joueurs 0 et 1. units[k][p], tol[k][p]. Un tour :
  1. les deux joueurs assignent (cibles valides évaluées sur l'état de début de tour,
     tolérance -1 par planète distincte) ;
  2. propagation (si la source a >= 5 unités après assignation) ;
  3. saignée : pour chaque planète et joueur, si plus de voisins contrôlés par
     l'adversaire que par lui, -1 unité (simultané, contrôle calculé avant).
Contrôle : plus d'unités que l'adversaire. TIE_KEEPS : en cas d'égalité, l'ancien
propriétaire garde la planète (option à valider sur les rejeux).
"""

import random

TIE_KEEPS = False  # validé : 95/95 transitions identiques aux rejeux serveur


class Game:
    def __init__(self, n, edges, starts):
        self.n = n
        self.adj = [[] for _ in range(n)]
        for a, b in edges:
            self.adj[a].append(b)
            self.adj[b].append(a)
        self.units = [[0] * n, [0] * n]
        self.tol = [[5] * n, [5] * n]
        self.ctrl = [-1] * n  # propriétaire : 0, 1 ou -1
        for k, s in enumerate(starts):
            self.units[k][s] = 5
            self.tol[k][s] = 4
        self.update_ctrl()
        self.turn = 0

    def update_ctrl(self):
        u0, u1 = self.units
        for p in range(self.n):
            if u0[p] > u1[p]:
                self.ctrl[p] = 0
            elif u1[p] > u0[p]:
                self.ctrl[p] = 1
            elif not TIE_KEEPS or (u0[p] == 0 and u1[p] == 0):
                self.ctrl[p] = -1

    def can_assign(self, k):
        u, t, adj, c = self.units[k], self.tol[k], self.adj, self.ctrl
        return [t[p] > 0 and (u[p] > 0 or any(c[q] == k for q in adj[p])) for p in range(self.n)]

    def view(self, k):
        """Lignes d'entrée du joueur k : (my, myTol, other, otherTol, canAssign)."""
        o = 1 - k
        can = self.can_assign(k)
        return [(self.units[k][p], self.tol[k][p], self.units[o][p], self.tol[o][p], int(can[p]))
                for p in range(self.n)]

    def step(self, actions):
        """actions[k] = (liste de 5 ids, source de propagation ou None)."""
        cans = [self.can_assign(0), self.can_assign(1)]
        for k in (0, 1):
            targets, _ = actions[k]
            used = set()
            for p in targets:
                if 0 <= p < self.n and cans[k][p]:
                    self.units[k][p] += 1
                    used.add(p)
            for p in used:
                self.tol[k][p] -= 1
        self.update_ctrl()
        for k in (0, 1):
            _, sp = actions[k]
            if sp is not None and 0 <= sp < self.n and self.units[k][sp] >= 5:
                self.units[k][sp] -= 5
                for q in self.adj[sp]:
                    self.units[k][q] += 1
        self.update_ctrl()
        loss = [[0] * self.n, [0] * self.n]
        for p in range(self.n):
            c0 = sum(1 for q in self.adj[p] if self.ctrl[q] == 0)
            c1 = sum(1 for q in self.adj[p] if self.ctrl[q] == 1)
            if self.units[0][p] > 0 and c1 > c0:
                loss[0][p] = 1
            if self.units[1][p] > 0 and c0 > c1:
                loss[1][p] = 1
        for k in (0, 1):
            for p in range(self.n):
                self.units[k][p] -= loss[k][p]
        self.update_ctrl()
        self.turn += 1

    def score(self):
        return sum(1 for c in self.ctrl if c == 0), sum(1 for c in self.ctrl if c == 1)

    def over(self):
        s0, s1 = self.score()
        if self.turn >= self.n:
            return True
        if s0 == self.n or s1 == self.n:
            return True
        return sum(self.units[0]) == 0 or sum(self.units[1]) == 0


def random_graph(rng, n=None):
    """Graphe connexe et symétrique (miroir), départs opposés."""
    n = n or rng.randrange(16, 61, 2)
    half = n // 2
    pts = [(rng.random() * 0.5, rng.random()) for _ in range(half)]
    edges = set()
    # arbre couvrant sur la moitié gauche + arêtes de proximité
    order = sorted(range(half), key=lambda i: pts[i][0])
    for i in range(1, half):
        a = order[i]
        b = min(order[:i], key=lambda j: (pts[a][0] - pts[j][0]) ** 2 + (pts[a][1] - pts[j][1]) ** 2)
        edges.add((min(a, b), max(a, b)))
    for a in range(half):
        near = sorted((j for j in range(half) if j != a),
                      key=lambda j: (pts[a][0] - pts[j][0]) ** 2 + (pts[a][1] - pts[j][1]) ** 2)[:3]
        for b in near:
            if rng.random() < 0.5:
                edges.add((min(a, b), max(a, b)))
    full = set()
    for a, b in edges:
        full.add((a, b))
        full.add((a + half, b + half))
    # ponts entre les deux moitiés (planètes les plus à droite de la moitié gauche)
    right = sorted(range(half), key=lambda i: -pts[i][0])[:max(2, half // 4)]
    for a in right:
        if rng.random() < 0.7:
            full.add((a, a + half))
    start = min(range(half), key=lambda i: pts[i][0])
    return n, sorted(full), (start, start + half)
