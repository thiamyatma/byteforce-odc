"""Squelette de bot CodinGame — Python 3.

Usage : copier, remplacer les TODO, ne pas toucher à la plomberie.
Debug : TOUT sur stderr. Rien d'autre que l'action sur stdout.
"""

import sys
import time
from dataclasses import dataclass, field

# ---------------------------------------------------------------- utilitaires

def log(*args):
    """Debug. Jamais sur stdout, sinon action illégale."""
    print(*args, file=sys.stderr, flush=True)


def read_ints():
    return [int(x) for x in input().split()]


# ------------------------------------------------------------------- l'état

@dataclass
class State:
    """Tout ce que le bot sait du jeu à un instant donné."""
    turn: int = 0
    # TODO: champs d'initialisation (taille de carte, constantes du jeu...)
    # TODO: champs rafraîchis à chaque tour
    entities: list = field(default_factory=list)


def read_init() -> State:
    """Lignes lues UNE SEULE FOIS, avant la boucle. TODO: coller le stub ici."""
    s = State()
    # exemple : width, height = read_ints()
    return s


def read_turn(s: State) -> None:
    """Lignes lues À CHAQUE TOUR. Tout lire, même ce qu'on n'utilise pas encore."""
    s.turn += 1
    s.entities.clear()
    # exemple :
    # n = int(input())
    # for _ in range(n):
    #     s.entities.append(read_ints())


# ---------------------------------------------------------------- la décision

FALLBACK = "WAIT"  # TODO: une action toujours légale, quoi qu'il arrive


def candidate_actions(s: State):
    """Toutes les actions légales possibles ce tour-ci."""
    # TODO
    return [FALLBACK]


def score(s: State, action) -> float:
    """Palier 1 : à quel point cette action est-elle bonne ? Plus haut = mieux.

    C'est ICI que se joue la performance du bot. Garder la fonction lisible :
    une somme de termes nommés, chacun avec son poids, qu'on règle un par un.
    """
    value = 0.0
    # value += 10.0 * gain_immediat(s, action)
    # value -= 5.0 * risque(s, action)
    return value


def decide(s: State) -> str:
    best, best_score = FALLBACK, float("-inf")
    for action in candidate_actions(s):
        v = score(s, action)
        if v > best_score:
            best, best_score = action, v
    return best


# ------------------------------------------------------------------ la boucle

def main():
    state = read_init()
    while True:
        read_turn(state)
        t0 = time.perf_counter()
        try:
            action = decide(state)
        except Exception as exc:                      # le bot reste en jeu
            log("ERREUR:", repr(exc))
            action = FALLBACK
        elapsed = (time.perf_counter() - t0) * 1000
        log(f"tour {state.turn} | {elapsed:.1f} ms | {action}")
        print(action)


if __name__ == "__main__":
    main()
