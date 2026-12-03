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
    dist: int = 0  # distance au checkpoint
    angle: int = 0  # écart orientation / direction du checkpoint, -180..180
    ox: int = 0  # adversaire
    oy: int = 0


def read_init() -> State:
    """Wood 2 : aucune entrée d'initialisation."""
    return State()


def read_turn(s: State) -> None:
    """Ligne 1 : x y cx cy dist angle. Ligne 2 : opponentX opponentY."""
    s.turn += 1
    s.x, s.y, s.cx, s.cy, s.dist, s.angle = read_ints()
    s.ox, s.oy = read_ints()


# ---------------------------------------------------------------- la décision

FALLBACK = "8000 4500 100"  # toujours légal, écrasé par fallback(s) si possible

SLOW_RADIUS = 1200  # sous cette distance, on lève le pied pour ne pas dépasser


def fallback(s: State) -> str:
    return f"{s.cx} {s.cy} 100"


def thrust(s: State) -> int:
    a = abs(s.angle)
    if a >= 90:
        return 0  # dos au checkpoint : tourner sur place
    t = 100.0 * (1 - a / 90)  # plus on est désaxé, moins on pousse
    if s.dist < SLOW_RADIUS:
        t *= max(0.4, s.dist / SLOW_RADIUS)
    return max(0, min(100, int(t)))


def candidate_actions(s: State):
    """Palier 2 : viser le checkpoint, puissance selon angle et distance."""
    return [f"{s.cx} {s.cy} {thrust(s)}"]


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
