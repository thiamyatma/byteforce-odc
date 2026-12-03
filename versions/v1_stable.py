"""Squelette de bot CodinGame — Python 3.

Usage : copier, remplacer les TODO, ne pas toucher à la plomberie.
Debug : TOUT sur stderr. Rien d'autre que l'action sur stdout.
"""

import sys
import time
from dataclasses import dataclass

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
    x: int = 0
    y: int = 0
    cx: int = 0  # prochain checkpoint
    cy: int = 0


def read_init() -> State:
    """Wood 3 : aucune entrée d'initialisation."""
    return State()


def read_turn(s: State) -> None:
    """Une ligne : x y nextCheckpointX nextCheckpointY."""
    s.turn += 1
    s.x, s.y, s.cx, s.cy = read_ints()


# ---------------------------------------------------------------- la décision

FALLBACK = "8000 4500 100"  # toujours légal, écrasé par fallback(s) si possible


def fallback(s: State) -> str:
    return f"{s.cx} {s.cy} 100"


def candidate_actions(s: State):
    """Wood 3 : viser le checkpoint plein gaz."""
    return [fallback(s)]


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
            action = fallback(state) if state.cx or state.cy else FALLBACK
        elapsed = (time.perf_counter() - t0) * 1000
        log(f"tour {state.turn} | {elapsed:.1f} ms | {action}")
        print(action, flush=True)


if __name__ == "__main__":
    main()
