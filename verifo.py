"""Verifikon zgjidhjet perfundimtare (solutions/{rasti}_final.json) me vleresuesin zyrtar.

    python verifo.py                 (te tre rastet)
    python verifo.py --case JWST     (vetem nje rast)
"""
import argparse
import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
CASES = ["ISS", "JWST", "Enterprise"]

ap = argparse.ArgumentParser()
ap.add_argument("--case", choices=CASES)
a = ap.parse_args()
cases = [a.case] if a.case else CASES

# skedaret lexohen para load_problem, sepse ai e ndryshon folderin e punes
solutions = []
for case in cases:
    path = os.path.join(ROOT, "solutions", f"{case}_final.json")
    if os.path.exists(path):
        solutions.append((case, [tuple(x) for x in json.load(open(path))]))
    else:
        print(f"{case}: mungon {os.path.basename(path)} (ekzekuto: python egzekuto.py --case {case})")

from src.load_problem import load_problem
from src.scoring import evaluate

for case, commands in solutions:
    print(f"{case:10}", evaluate(load_problem(case), commands), flush=True)
