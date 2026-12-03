#!/usr/bin/env python3
"""Mesure le temps de réponse d'un bot sur une entrée enregistrée.

    python timeit_turn.py bot.py tests/t1.txt --runs 20 --limit 50

Affiche le temps médian et surtout le PIRE temps : c'est lui qui disqualifie.
"""

import argparse
import statistics
import subprocess
import sys
import time


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bot")
    ap.add_argument("input_file")
    ap.add_argument("--runs", type=int, default=20)
    ap.add_argument("--limit", type=float, default=50.0,
                    help="limite de temps par tour en ms, selon l'énoncé")
    args = ap.parse_args()

    data = open(args.input_file, "rb").read()
    times, last_out = [], b""

    for _ in range(args.runs):
        t0 = time.perf_counter()
        proc = subprocess.run([sys.executable, args.bot], input=data,
                              capture_output=True)
        times.append((time.perf_counter() - t0) * 1000)
        last_out = proc.stdout
        if proc.returncode != 0:
            print("LE BOT A PLANTÉ :", file=sys.stderr)
            print(proc.stderr.decode(errors="replace"), file=sys.stderr)
            return 1

    worst = max(times)
    print(f"sortie    : {last_out.decode(errors='replace').strip()!r}")
    print(f"médiane   : {statistics.median(times):.1f} ms")
    print(f"pire      : {worst:.1f} ms")
    print(f"limite    : {args.limit:.0f} ms")
    # Le lancement de l'interpréteur est compté ici : la vraie marge est meilleure.
    if worst > args.limit * 0.5:
        print("MARGE INSUFFISANTE — viser moins de 50 % de la limite.")
    else:
        print("Marge correcte.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
