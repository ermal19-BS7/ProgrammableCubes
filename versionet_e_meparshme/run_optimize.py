"""Shkurton zgjidhjen perfundimtare te nje rasti me optimizuesin C++ dhe e verifikon.

Perdorimi:
    python versionet_e_meparshme/run_optimize.py --case ISS          (rreth 2 minuta)
    python versionet_e_meparshme/run_optimize.py --case JWST         (rreth 15 minuta)
    python versionet_e_meparshme/run_optimize.py --case Enterprise   (disa ore)

Hyrja: zgjidhja e algoritmit kryesor te solutions/ (p.sh. JWST_cpp.json).
Dalja: solutions/{rasti}_opt.json, vetem nese eshte me e mire se ajo qe ekziston.
Me te njejtin numer iteracionesh dhe seed rezultati del gjithmone i njejte.

Per te vazhduar optimizimin nga zgjidhja e optimizuar ekzistuese:
    python versionet_e_meparshme/run_optimize.py --case Enterprise --input Enterprise_opt.json --iters 20000 --seed 2
"""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))

import argparse
import json
import os
import shutil
import subprocess
import sys

import numpy as np

from src.load_problem import load_problem, PROJECT_ROOT
from src.scoring import evaluate

OPT_DIR = os.path.join(PROJECT_ROOT, "optimize_cpp")
WORK = os.path.join(OPT_DIR, "work")
SRC = os.path.join(OPT_DIR, "optimizer.cpp")
EXE = os.path.join(OPT_DIR, "optimizer.exe" if os.name == "nt" else "optimizer")

CONFIG = {
    "ISS": {"input": "ISS_reverse_py.json", "iters": 100000, "seed": 1},
    "JWST": {"input": "JWST_cpp.json", "iters": 60000, "seed": 1},
    "Enterprise": {"input": "Enterprise_cpp.json", "iters": 150000, "seed": 1},
}


def compile_if_needed():
    if os.path.exists(EXE) and os.path.getmtime(EXE) >= os.path.getmtime(SRC):
        return
    cxx = shutil.which("g++")
    if cxx is None:
        sys.exit("Nuk u gjet g++. Instalo MSYS2/MinGW dhe provo perseri.")
    print("Po kompilohet optimizuesi...", flush=True)
    subprocess.run([cxx, "-O2", "-o", EXE, SRC], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", default="ISS", choices=list(CONFIG))
    ap.add_argument("--iters", type=int, help="numri i iteracioneve (parazgjedhja sipas rastit)")
    ap.add_argument("--seed", type=int)
    ap.add_argument("--input", help="skedari i zgjidhjes ne solutions/ qe do te shkurtohet")
    a = ap.parse_args()
    cfg = CONFIG[a.case]
    iters = a.iters or cfg["iters"]
    seed = a.seed if a.seed is not None else cfg["seed"]
    infile = a.input or cfg["input"]

    data = json.load(open(os.path.join(PROJECT_ROOT, "solutions", infile)))
    commands = data["commands"] if isinstance(data, dict) else data
    opt_path = os.path.join(PROJECT_ROOT, "solutions", f"{a.case}_opt.json")
    existing = [tuple(x) for x in json.load(open(opt_path))] if os.path.exists(opt_path) else None

    problem = load_problem(a.case)
    init_pos = np.array(problem["initial_config"]).astype(int).tolist()
    tgt_pos = np.array(problem["target_config"]).astype(int).tolist()
    init_types = [int(t) for t in problem["initial_types"]]
    tgt_types = [int(t) for t in problem["target_types"]]

    os.makedirs(WORK, exist_ok=True)
    compile_if_needed()

    prob_file = os.path.join(WORK, f"{a.case}.txt")
    with open(prob_file, "w") as f:
        f.write(f"{len(init_pos)} {int(problem['num_cube_types'])} {int(problem['max_cmds'])} 0.3\n")
        for p, t in zip(init_pos, init_types):
            f.write(f"{p[0]} {p[1]} {p[2]} {t}\n")
        for p, t in zip(tgt_pos, tgt_types):
            f.write(f"{p[0]} {p[1]} {p[2]} {t}\n")
    in_file = os.path.join(WORK, f"{a.case}_in.cmd")
    out_file = os.path.join(WORK, f"{a.case}_out.cmd")
    with open(in_file, "w") as f:
        for c, m in commands:
            f.write(f"{int(c)} {int(m)}\n")

    print(f"Po optimizohet {a.case}: {iters} iteracione, seed {seed}", flush=True)
    proc = subprocess.Popen([EXE, prob_file, in_file, out_file, str(iters), str(seed)],
                            stdout=subprocess.PIPE, text=True)
    for line in proc.stdout:
        print(line.rstrip(), flush=True)
    if proc.wait() != 0:
        sys.exit("Optimizuesi deshtoi.")

    opt = [tuple(map(int, l.split())) for l in open(out_file) if l.strip()]
    before = evaluate(problem, [tuple(x) for x in commands])
    after = evaluate(problem, opt)
    print("PARA:", before)
    print("PAS: ", after)
    out = os.path.join(PROJECT_ROOT, "solutions", f"{a.case}_opt.json")
    best = before["fitness"]
    if existing is not None:
        prev = evaluate(problem, existing)
        print("EKZISTUESI:", prev)
        best = min(best, prev["fitness"])
    if after["fitness"] < best:
        json.dump([list(x) for x in opt], open(out, "w"))
        print("ruajtur", out)
    else:
        print("Nuk u gjet zgjidhje me e mire se ajo qe ekziston; asgje nuk u ruajt.")


if __name__ == "__main__":
    main()
