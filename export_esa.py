"""Kthen zgjidhjet perfundimtare ne formatin e dorezimit te ESA-s (optimize.esa.int).

    python export_esa.py

Krijon solutions/esa/{rasti}_submission.json. Secili skedar ngarkohet te
https://optimize.esa.int/submit per problemin perkates te SpOC 3 Programmable Cubes.
"""
import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
SOLUTIONS = {
    "ISS": "ISS_reverse_py.json",
    "JWST": "JWST_cpp.json",
    "Enterprise": "Enterprise_cpp.json",
}


def build_chromosome(commands, max_cmds):
    # [kubi, levizja, kubi, levizja, ..., -1], i mbushur deri ne gjatesine 2*max_cmds+1
    x = []
    for cube, move in commands:
        x += [int(cube), int(move)]
    x.append(-1)
    length = 2 * max_cmds + 1
    if len(x) > length:
        raise ValueError("Shume komanda per kete rast")
    x += [0] * (length - len(x) - 1)
    if len(x) < length:
        x.append(-1)
    return x


out_dir = os.path.join(ROOT, "solutions", "esa")
os.makedirs(out_dir, exist_ok=True)
for case, fn in SOLUTIONS.items():
    data = json.load(open(os.path.join(ROOT, "solutions", fn)))
    commands = data["commands"] if isinstance(data, dict) else data
    setup = json.load(open(os.path.join(ROOT, "Challenge", "problems", f"{case}.json")))
    x = build_chromosome(commands, setup["max_cmds"])
    entry = {
        "decisionVector": x,
        "problem": case.lower(),
        "challenge": "spoc-3-programmable-cubes",
        "name": f"{case} reverse greedy BFS",
        "description": "Reverse construction (greedy + BFS) with dig, eviction and bridge repair",
    }
    out = os.path.join(out_dir, f"{case}_submission.json")
    with open(out, "w") as f:
        json.dump([entry], f)
    print(f"{case}: {len(commands)} komanda -> {out}")
