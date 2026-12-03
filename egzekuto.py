"""Nje skedar per te tre rastet: ISS, JWST dhe Enterprise.

    python egzekuto.py --case ISS          (disa minuta)
    python egzekuto.py --case JWST         (rreth 1 ore)
    python egzekuto.py --case Enterprise   (disa ore)

Te dyja menyrat perdorin te njejtin algoritem: zgjidhjen e kundert (greedy + BFS + renditja conn),
me riparim lokal (dig, evikim, ure) dhe fix-up nga konfigurimi fillestar.

Menyra A: receta me hapa te fiksuar, e gjetur me eksperimente ne rastin me te veshtire (Enterprise):
  rinisje me prioritet, dy raunde evikimi, dy raunde ure, zhvendosje e nje kubi, fix-up.
Menyra B (nese A nuk e plotson zgjidhjen): procedura adaptive, ku vendimet merren nga vete programi:
  1. zgjidhja e kundert
  2. rinisje nga e para pa kubet qe bllokojne kubet e ngecur
  3. raunde riparimi derisa nuk ka me permiresim
  4. fix-up; nese nuk mjafton, kubet e ngecur zhvendosen nje nga nje ne qeliza te lira afer
  nese nje prove nuk mjafton, provohet me seed tjeter dhe kubet e ngecur levizen te paret.
Ne fund optimizuesi (LNS) e shkurton zgjidhjen dhe gjithcka verifikohet me vleresuesin zyrtar.

Dalja: solutions/{rasti}_final.json (pas optimizimit) dhe {rasti}_final_algoritmi.json.
Rezultatet e ndermjetme ruhen te reverse_cpp/work/egzekuto/; nje ekzekutim i nderprere
vazhdon nga hapi i fundit i perfunduar (--fresh e nis nga e para).
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time

import numpy as np

from src.load_problem import load_problem, PROJECT_ROOT
from src.scoring import evaluate

CPP_DIR = os.path.join(PROJECT_ROOT, "reverse_cpp")
SRC = os.path.join(CPP_DIR, "reverse_solver.cpp")
EXE = os.path.join(CPP_DIR, "reverse_solver.exe" if os.name == "nt" else "reverse_solver")
OPT_DIR = os.path.join(PROJECT_ROOT, "optimize_cpp")
OPT_SRC = os.path.join(OPT_DIR, "optimizer.cpp")
OPT_EXE = os.path.join(OPT_DIR, "optimizer.exe" if os.name == "nt" else "optimizer")

# Te njejtat parametra per te tre rastet
BASE = {"DIG": "4", "DIGRAD": "3", "DIGRAD2": "2", "DIGM": "40", "PARK": "5"}
REPAIRS = [
    {"EVICTF": "3"},
    {"EVICTF": "4"},
    {"EVICTF": "3", "BRLEG": "1", "BRDIG": "3"},
    {"EVICTF": "3", "EVICTR": "3", "BRLEG": "1", "BRDIG": "3"},
]
FIX = {"EVICTF": "3", "EVICTC": "3", "BRIDGE": "1", "BRDIG": "3", "BRK": "6", "BRS": "80", "BRMD": "150",
       "BRMS": "200000", "BRMAX": "4", "BRDROP": "0", "DIGMD": "200", "DIGMS": "400000", "REACHMS": "1000000",
       "DIG": "4", "DIGRAD": "3", "DIGRAD2": "2", "DIGM": "30", "PARK": "5"}
PSEUDO_ENV = {"DIG": "4", "DIGRAD": "3", "DIGRAD2": "3", "DIGM": "30", "PARK": "5", "REACHMS": "1000000"}
MAX_FAILS = 4          # raunde riparimi pa permiresim para se te kalohet te fix-up
MAX_ATTEMPTS = 10      # provat me seed te ndryshem
SEC_PER_CUBE = 4       # kufiri i kohes per hapat e riparimit: 4 sekonda per kub
OPT_ITERS = 60000      # iteracionet e optimizuesit

# Menyra A: receta me hapa te fiksuar, e gjetur me eksperimente ne rastin me te veshtire
# (Enterprise). Kubet ne liste qe nuk ekzistojne ne nje rast te caktuar thjesht anashkalohen.
RECIPE_PRIO = [2, 14, 33, 120, 300, 830, 1269, 1393, 1399]
RECIPE_STOPAT = 1456
RECIPE = [
    ("A2_evikim", 5, {"EVICTF": "3"}),
    ("A3_evikim", 35, {"EVICTF": "4"}),
    ("A4_ure", 33, {"EVICTF": "3", "BRLEG": "1", "BRDIG": "3"}),
    ("A5_ure", 39, {"EVICTF": "3", "EVICTR": "3", "BRLEG": "1", "BRDIG": "3"}),
]
RECIPE_PSEUDO = "1042 3"


def compile_if_needed(src, exe):
    if os.path.exists(exe) and os.path.getmtime(exe) >= os.path.getmtime(src):
        return
    cxx = shutil.which("g++")
    if cxx is None:
        sys.exit("Nuk u gjet g++. Instalo MSYS2/MinGW dhe provo perseri.")
    print("Po kompilohet", os.path.basename(src), "...", flush=True)
    subprocess.run([cxx, "-O2", "-o", exe, src], check=True)


def write_problem(path, header, start_pos, start_types, goal_pos, goal_types):
    with open(path, "w") as f:
        f.write(header + "\n")
        for p, t in zip(start_pos, start_types):
            f.write(f"{p[0]} {p[1]} {p[2]} {t}\n")
        for p, t in zip(goal_pos, goal_types):
            f.write(f"{p[0]} {p[1]} {p[2]} {t}\n")


def read_cmds(path):
    return [tuple(map(int, l.split())) for l in open(path) if l.strip()]


def read_pos(path):
    return [tuple(map(int, l.split())) for l in open(path) if l.strip()]


class Runner:
    """Ekzekuton programin C++ dhe e ruan rezultatin e cdo hapi (per vazhdim pas nderprerjes)."""

    def __init__(self, work, n):
        self.work = work
        self.n = n

    def run(self, name, prob_file, env_extra, seed, resume=None, maxd=60, maxst=20000, ur=3, limit=None,
            evict=None):
        out = os.path.join(self.work, name + ".cmd")
        info = out + ".json"
        if os.path.exists(info):
            r = json.load(open(info))
            r["file"] = out
            print(f"[{name}] i ruajtur: {r['correct']}/{self.n} kube, {r['cmds']} komanda", flush=True)
            return r
        env = dict(os.environ)
        env.update(env_extra)
        if resume:
            env["RESUME"] = resume
        env["CKPT"] = out + ".ckpt"
        args = [EXE, prob_file, str(maxd), str(maxst), out, "conn", "0.1", str(seed), "2", str(ur), "0", "3"]
        if evict:
            args.append(evict)
        t0 = time.time()
        try:
            res = subprocess.run(args, env=env, capture_output=True, text=True, timeout=limit)
        except subprocess.TimeoutExpired:
            r = {"correct": -1, "cmds": 0, "file": out, "stuck": []}
            json.dump(r, open(info, "w"))
            print(f"[{name}] u nderpre pas {limit} s (pa permiresim)", flush=True)
            return r
        line = [l for l in res.stdout.split("\n") if l.startswith("RESULT")]
        correct, cmds = -1, 0
        if line:
            parts = line[0].split()
            correct, cmds = int(parts[2]), int(parts[4])
        elif os.path.exists(out):
            cmds = len(read_cmds(out))
        stuck = []
        if os.path.exists(out + ".stuck"):
            stuck = [int(l.split()[0]) for l in open(out + ".stuck") if l.strip()]
        r = {"correct": correct, "cmds": cmds, "file": out, "stuck": stuck}
        json.dump(r, open(info, "w"))
        shown = f"{correct}/{self.n} kube, " if correct >= 0 else ""
        print(f"[{name}] {shown}{cmds} komanda ({time.time() - t0:.0f} s)", flush=True)
        return r


def blockers(stuck, start_pos, start_types, goal_pos, goal_types):
    """Kubet qe jane ne vendin e duhur qe ne fillim dhe prekin nje kub qe ngec."""
    goal = {tuple(p): t for p, t in zip(goal_pos, goal_types)}
    placed = [i for i, (p, t) in enumerate(zip(start_pos, start_types)) if goal.get(tuple(p)) == t]
    out = set()
    for w in stuck:
        for i in placed:
            if sum(abs(a - b) for a, b in zip(start_pos[i], start_pos[w])) == 1:
                out.add(i)
    return sorted(out)


def better(a, b):
    return (a["correct"], -a["cmds"]) > (b["correct"], -b["cmds"])


def backward_to_forward(P, rev_cmds, end_pos, fix_cmds, start_pos):
    """Kubet e problemit te kundert marrin ID-te e kubeve te verteta; komandat kthehen mbrapsht."""
    index = {p: i for i, p in enumerate(start_pos)}
    mapping = {}
    for k2, pos in enumerate(end_pos):
        i = index.get(tuple(pos))
        if i is None or P["init_types"][i] != P["tgt_types"][k2]:
            return None
        mapping[k2] = i
    return list(fix_cmds) + [(mapping[k2], m ^ 1) for k2, m in reversed(rev_cmds)]


def recipe_solve(P, work):
    """Menyra A: receta me hapa te fiksuar. Kthen komandat perpara, ose None."""
    n, header = P["n"], P["header"]
    R = Runner(work, n)
    rev_file = os.path.join(work, "rev.txt")
    write_problem(rev_file, header, P["tgt_pos"], P["tgt_types"], P["init_pos"], P["init_types"])
    prio_file = os.path.join(work, "prio.txt")
    open(prio_file, "w").write(" ".join(map(str, RECIPE_PRIO)) + "\n")
    out1 = os.path.join(work, "A1_prioritet.cmd")
    prev = R.run("A1_prioritet", rev_file, {**BASE, "PRIO": prio_file, "STOPAT": str(RECIPE_STOPAT),
                                            "STOPOUT": out1}, seed=1)
    for name, seed, extra in RECIPE:
        r = R.run(name, rev_file, {**BASE, **extra}, seed=seed, resume=prev["file"])
        if not os.path.exists(r["file"]):
            return None
        prev = r
    pr = R.run("A6_zhvendosje", rev_file, {**PSEUDO_ENV, "PSEUDO": RECIPE_PSEUDO}, seed=1, resume=prev["file"], ur=0)
    if not os.path.exists(pr["file"] + ".end"):
        return None
    rev_cmds, end_pos = read_cmds(pr["file"]), read_pos(pr["file"] + ".end")
    fix_file = os.path.join(work, "fix.txt")
    write_problem(fix_file, header, P["init_pos"], P["init_types"], end_pos, P["tgt_types"])
    fr = R.run("A7_fixup", fix_file, FIX, seed=2, maxd=100, maxst=200000)
    if fr["correct"] != n:
        return None
    return backward_to_forward(P, rev_cmds, end_pos, read_cmds(fr["file"]), read_pos(fr["file"] + ".end"))


def attempt_solve(P, work, attempt, prio):
    """Nje prove e plote me seed-in 'attempt'. Kthen (komandat perpara ose None, kubet e ngecur)."""
    n, header = P["n"], P["header"]
    R = Runner(work, n)
    rev_file = os.path.join(work, "rev.txt")
    write_problem(rev_file, header, P["tgt_pos"], P["tgt_types"], P["init_pos"], P["init_types"])
    base_env = dict(BASE)
    if prio:
        prio_file = os.path.join(work, "prio.txt")
        open(prio_file, "w").write(" ".join(map(str, prio)) + "\n")
        base_env["PRIO"] = prio_file

    # 1. zgjidhja e kundert
    best = R.run("1_baza", rev_file, base_env, seed=attempt)
    # 2. rinisje pa kubet qe bllokojne kubet e ngecur
    if best["correct"] < n and best["stuck"]:
        ev = blockers(best["stuck"], P["tgt_pos"], P["tgt_types"], P["init_pos"], P["init_types"])
        evict = os.path.join(work, "evict.txt")
        open(evict, "w").write("\n".join(map(str, ev)) + "\n")
        r = R.run("2a_evikim", rev_file, base_env, seed=attempt, evict=evict)
        if better(r, best):
            best = r
    # 3. raunde riparimi derisa nuk ka permiresim
    fails, k = 0, 0
    while best["correct"] < n and fails < MAX_FAILS:
        k += 1
        r = R.run(f"3_riparim{k}", rev_file, {**BASE, **REPAIRS[(k - 1) % len(REPAIRS)]},
                  seed=100 * attempt + k, resume=best["file"], limit=SEC_PER_CUBE * n)
        if r["correct"] > best["correct"]:
            best, fails = r, 0
        else:
            fails += 1
    stuck = best["stuck"]
    rev_cmds = read_cmds(best["file"])
    end_pos = read_pos(best["file"] + ".end")

    # 4. fix-up nga konfigurimi fillestar. Nese mbeten kube, kubet e ngecur zhvendosen nje nga nje
    #    ne qeliza te lira afer; nje zhvendosje mbahet vetem nese fix-up pas saj vendos me shume kube.
    fix_cmds, start_pos = [], [tuple(p) for p in P["init_pos"]]
    if best["correct"] < n:

        def try_fix(label, f):
            ep = read_pos(f + ".end")
            fix_file = os.path.join(work, f"fix_{label}.txt")
            write_problem(fix_file, header, P["init_pos"], P["init_types"], ep, P["tgt_types"])
            fr = R.run(f"5_fixup_{label}", fix_file, FIX, seed=attempt + 1, maxd=100, maxst=200000,
                       limit=SEC_PER_CUBE * n)
            return fr, ep

        cur = best["file"]
        fr, ep = try_fix("ashtu", cur)
        best_fix = fr["correct"]
        k = 0
        while fr["correct"] < n and k < len(stuck):
            w = stuck[k]
            k += 1
            pr = R.run(f"4_zhvendos_{w}_pas_{k}", rev_file, {**PSEUDO_ENV, "PSEUDO": f"{w} 3"}, seed=attempt,
                       resume=cur, ur=0, limit=SEC_PER_CUBE * n)
            if not os.path.exists(pr["file"] + ".end") or pr["cmds"] <= len(read_cmds(cur)):
                continue
            fr2, ep2 = try_fix(f"{w}_pas_{k}", pr["file"])
            if fr2["correct"] > best_fix:
                best_fix, cur, fr, ep = fr2["correct"], pr["file"], fr2, ep2
        if fr["correct"] < n:
            return None, stuck
        rev_cmds, end_pos = read_cmds(cur), ep
        fix_cmds = read_cmds(fr["file"])
        start_pos = read_pos(fr["file"] + ".end")

    # 5. kthimi i komandave mbrapsht
    return backward_to_forward(P, rev_cmds, end_pos, fix_cmds, start_pos), stuck


def optimize(P, work, fw):
    fwd_file = os.path.join(work, "forward.txt")
    write_problem(fwd_file, P["header"], P["init_pos"], P["init_types"], P["tgt_pos"], P["tgt_types"])
    in_file = os.path.join(work, "opt_in.cmd")
    out_file = os.path.join(work, "opt_out.cmd")
    with open(in_file, "w") as f:
        for c, m in fw:
            f.write(f"{int(c)} {int(m)}\n")
    print(f"Po optimizohet ({OPT_ITERS} iteracione)...", flush=True)
    proc = subprocess.Popen([OPT_EXE, fwd_file, in_file, out_file, str(OPT_ITERS), "1"], stdout=subprocess.PIPE,
                            text=True)
    for line in proc.stdout:
        print(line.rstrip(), flush=True)
    if proc.wait() != 0:
        return None
    return read_cmds(out_file)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", default="ISS", choices=["ISS", "JWST", "Enterprise"])
    ap.add_argument("--fresh", action="store_true", help="fshin rezultatet e ndermjetme dhe fillon nga e para")
    a = ap.parse_args()

    problem = load_problem(a.case)
    init_pos = np.array(problem["initial_config"]).astype(int).tolist()
    tgt_pos = np.array(problem["target_config"]).astype(int).tolist()
    P = {
        "n": len(init_pos),
        "header": f"{len(init_pos)} {int(problem['num_cube_types'])} {int(problem['max_cmds'])} 0.3",
        "init_pos": init_pos,
        "tgt_pos": tgt_pos,
        "init_types": [int(t) for t in problem["initial_types"]],
        "tgt_types": [int(t) for t in problem["target_types"]],
    }

    base_work = os.path.join(CPP_DIR, "work", "egzekuto", a.case)
    if a.fresh and os.path.exists(base_work):
        shutil.rmtree(base_work)
    os.makedirs(base_work, exist_ok=True)
    compile_if_needed(SRC, EXE)
    compile_if_needed(OPT_SRC, OPT_EXE)

    print("=== Menyra A: receta me hapa te fiksuar ===", flush=True)
    work_a = os.path.join(base_work, "receta")
    os.makedirs(work_a, exist_ok=True)
    fw = recipe_solve(P, work_a)
    prio = []
    if fw is None:
        print("Menyra A nuk e plotesoi zgjidhjen.", flush=True)
        print("=== Menyra B: procedura adaptive ===", flush=True)
    for attempt in range(1, MAX_ATTEMPTS + 1):
        if fw is not None:
            break
        print(f"--- Prova {attempt} ---", flush=True)
        work = os.path.join(base_work, f"prova{attempt}")
        os.makedirs(work, exist_ok=True)
        fw, stuck = attempt_solve(P, work, attempt, prio)
        if fw is not None:
            break
        prio = sorted(set(prio) | set(stuck))
        print(f"Kjo prove nuk e plotesoi zgjidhjen; prova tjeter u jep prioritet {len(prio)} kubeve.", flush=True)
    if fw is None:
        sys.exit("Zgjidhja nuk u plotesua pas te gjitha provave.")

    res = evaluate(problem, fw)
    print("VERIFIKIM (algoritmi):", res, flush=True)
    sol_dir = os.path.join(PROJECT_ROOT, "solutions")
    json.dump([list(map(int, x)) for x in fw], open(os.path.join(sol_dir, f"{a.case}_final_algoritmi.json"), "w"))

    final = fw
    opt = optimize(P, base_work, fw)
    if opt is not None:
        r2 = evaluate(problem, opt)
        print("VERIFIKIM (pas optimizimit):", r2, flush=True)
        if r2["fitness"] <= res["fitness"]:
            final = opt
    out = os.path.join(sol_dir, f"{a.case}_final.json")
    json.dump([list(map(int, x)) for x in final], open(out, "w"))
    print("ruajtur", out)


if __name__ == "__main__":
    main()
