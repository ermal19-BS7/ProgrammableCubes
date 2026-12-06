"""Shfaq rezultatin me te mire te arritur per secilin rast.

    python rezultatet.py              (rezultati me i mire per secilin rast)
    python rezultatet.py --te-gjitha  (te gjitha zgjidhjet e gjetura, te renditura)

Kontrollon cdo zgjidhje te solutions/ (edhe te solutions/provat/) me vleresuesin zyrtar te ESA-s dhe zgjedh
ate me fitness me te ulet (me te mire).
"""
import argparse
import glob
import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
CASES = ["ISS", "JWST", "Enterprise"]


def read_commands(path):
    data = json.load(open(path))
    if isinstance(data, dict):
        data = data.get("commands", data.get("decisionVector"))
    if isinstance(data, list) and data and isinstance(data[0], dict):
        data = data[0].get("decisionVector")
    if not data:
        return None
    if isinstance(data[0], (list, tuple)):
        return [(int(c), int(m)) for c, m in data]
    cmds = []
    for i in range(0, len(data) - 1, 2):
        if data[i] == -1:
            break
        cmds.append((int(data[i]), int(data[i + 1])))
    return cmds


ap = argparse.ArgumentParser()
ap.add_argument("--te-gjitha", action="store_true")
a = ap.parse_args()

# skedaret lexohen para load_problem, sepse ai e ndryshon folderin e punes
found = {case: [] for case in CASES}
for case in CASES:
    paths = glob.glob(os.path.join(ROOT, "solutions", f"{case}_*.json"))
    paths += glob.glob(os.path.join(ROOT, "solutions", "provat", f"{case}_*.json"))
    for path in sorted(paths):
        try:
            cmds = read_commands(path)
        except (ValueError, KeyError, TypeError, IndexError):
            cmds = None
        if cmds:
            found[case].append((os.path.relpath(path, os.path.join(ROOT, "solutions")).replace(os.sep, "/"), cmds))

from src.load_problem import load_problem
from src.scoring import evaluate

print(f"{'Rasti':11}{'Fitness':>10}{'Kube':>13}{'Komanda':>10}   Skedari")
for case in CASES:
    problem = load_problem(case)
    n = len(problem["initial_config"])
    results = []
    for name, cmds in found[case]:
        r = evaluate(problem, cmds)
        results.append((float(r["fitness"]), r.get("correct", "-"), r["commands"], name))
    results.sort()
    for fit, correct, ncmd, name in (results if a.te_gjitha else results[:1]):
        print(f"{case:11}{fit:>10.4f}{f'{correct}/{n}':>13}{ncmd:>10}   {name}")
    if a.te_gjitha:
        print()
