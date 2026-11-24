"""Verifikon zgjidhjet e ruajtura te solutions/ me vleresuesin zyrtar.

Perdorimi:
    python verifo.py                 (te tre rastet)
    python verifo.py --case JWST     (vetem nje rast)

Per secilin rast kontrollohet zgjidhja e algoritmit kryesor dhe, nese ekziston,
zgjidhja e optimizuar ({rasti}_opt.json).
"""
import argparse
import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
FILES = {
    "ISS": ["ISS_reverse_py.json", "ISS_opt.json"],
    "JWST": ["JWST_cpp.json", "JWST_opt.json"],
    "Enterprise": ["Enterprise_cpp.json", "Enterprise_opt.json"],
}

ap = argparse.ArgumentParser()
ap.add_argument("--case", choices=list(FILES))
a = ap.parse_args()
cases = [a.case] if a.case else list(FILES)

# skedaret lexohen para load_problem, sepse ai e ndryshon folderin e punes
solutions = []
for case in cases:
    for fn in FILES[case]:
        path = os.path.join(ROOT, "solutions", fn)
        if os.path.exists(path):
            data = json.load(open(path))
            solutions.append((case, fn, [tuple(x) for x in (data["commands"] if isinstance(data, dict) else data)]))

from src.load_problem import load_problem
from src.scoring import evaluate

for case, fn, commands in solutions:
    print(f"{case:10} {fn:24}", evaluate(load_problem(case), commands), flush=True)
