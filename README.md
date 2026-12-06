# Programmable Cubes (ESA SpOC 3, Challenge 3)

Projekt në lëndën **Dizajni dhe Analiza e Algoritmeve**. Zgjidhim sfidën Programmable Cubes të ESA-s
(Space Optimisation Competition 3): një grup kubesh që lëvizin duke u rrotulluar rreth njëri-tjetrit
duhet të shndërrohet nga një konfigurim fillestar në një formë objektiv (ISS, JWST, Enterprise), duke e
mbajtur grupin të lidhur gjatë gjithë kohës.

## Ekzekutimi

Një skedar i vetëm dhe e njëjta komandë për të tre rastet:

```
python egzekuto.py --case ISS
python egzekuto.py --case JWST
python egzekuto.py --case Enterprise
```

`python main.py --case ...` bën të njëjtën gjë. Rezultati ruhet te `solutions/{rasti}_final.json`
(dhe para optimizimit te `{rasti}_final_algoritmi.json`).

Rezultati më i mirë i arritur për secilin rast, i kontrolluar me vlerësuesin zyrtar:

```
python rezultatet.py
python rezultatet.py --te-gjitha     # të gjitha zgjidhjet, të renditura
```

Hapat e ndërmjetëm ruhen te `reverse_cpp/work/egzekuto/`. Nëse ekzekutimi ndërpritet, komanda e
njëjtë vazhdon nga hapi i fundit; `--fresh` e nis nga e para.

## Rezultatet

| Rasti | Kube | Kube të sakta | Fitness (`egzekuto.py`) | Mënyra | Koha (afërsisht) |
|---|---|---|---|---|---|
| ISS | 148 | 148 / 148 | -0.9891 | B | 5 min |
| JWST | 643 | 643 / 643 | -0.9815 | B | 1 orë |
| Enterprise | 1 472 | 1 472 / 1 472 | -0.9789 | A | 3-4 orë |

Rezultatet më të mira të arritura gjatë zhvillimit, me optimizim më të gjatë (`versionet_e_meparshme/run_optimize.py`), janë
ISS -0.9902, JWST -0.9832 dhe Enterprise -0.9810; `python rezultatet.py` i shfaq.

Pragu i projektit është fitness ≤ -0.9. Si krahasim, zgjidhësi i parë greedy që i lëviz kubet nga
fillimi drejt objektivit arriti vetëm -0.85 (ISS), -0.59 (JWST) dhe -0.71 (Enterprise).

## Formula e vlerësimit

```
score   = 0.9 · C/N + 0.1 · (1 − L/Lmax)
fitness = −(score − offset) / (1 − offset)
```

`C/N` është pjesa e kubeve në vendin e duhur (90% e pikëve), `L/Lmax` pjesa e komandave të përdorura
(10%), dhe `offset` vlera e konfigurimit fillestar pa asnjë lëvizje. -1 është rezultati më i mirë.

## Algoritmi

`egzekuto.py` përdor të njëjtin algoritëm për të tre rastet:

- **Zgjidhja e kundërt.** Konfigurimi fillestar është i hollë, objektivi i dendur. E zgjidhim problemin
  mbrapsht (nga objektivi drejt fillimit), ku kubet bllokohen shumë më rrallë, dhe në fund e kthejmë
  listën e komandave (lëvizja `m` ka të kundërtën `m XOR 1`).
- **BFS** gjen për çdo kub rrugën më të shkurtër drejt një vendi të lirë të tipit të tij.
- **Greedy me renditje `conn`**: kubet vendosen një nga një, së pari në vendet që lidhen me pjesët e
  ndërtuara, që forma të mos lërë vrima.
- **Riparim lokal** (Large Neighborhood Search, destroy and repair) për kubet që ngecin: **dig** (heq
  përkohësisht deri në 4 kube përreth), **evikim** (rindërton pjesën rreth vendeve të lira) dhe **urë**
  (lidhje alternative për kubet që janë pika prerjeje).
- **Fix-up nga fillimi**: kubet e fundit rregullohen me një plan të vogël përpara, që ekzekutohet para
  planit të kthyer.
- **Optimizuesi** (LNS mbi zgjidhjen e gatshme): e lëviz një kub më herët ose më vonë në kohë, këmben
  destinacionet e dy kubeve të të njëjtit tip dhe bashkon lëvizjet e të njëjtit kub; një ndryshim
  pranohet vetëm nëse zgjidhja mbetet e vlefshme dhe më e shkurtër.

Hapat e riparimit kombinohen në dy mënyra:

- **Mënyra A, receta me hapa të fiksuar.** U gjet me eksperimente në rastin më të vështirë (Enterprise):
  rinisje me prioritet, dy raunde evikimi, dy raunde ure, zhvendosja e një kubi dhe fix-up.
- **Mënyra B, procedura adaptive**, nëse A nuk e plotëson zgjidhjen. Vendimet i merr vetë programi:
  heq kubet që bllokojnë kubet e ngecur dhe e rinis zgjidhjen, bën raunde riparimi derisa nuk ka më
  përmirësim, dhe zhvendos një nga një kubet e ngecur para fix-up-it. Nëse një provë nuk mjafton,
  provon me seed tjetër dhe u jep prioritet kubeve që ngecën.

ISS dhe JWST zgjidhen me mënyrën B, Enterprise me mënyrën A. Ti ekzekuton të njëjtën komandë për të tre.

Pjesa e rëndë është në C++ (`reverse_cpp/reverse_solver.cpp`, `optimize_cpp/optimizer.cpp`) vetëm për
shpejtësi: kontrollet e lëvizjeve bëhen miliona herë dhe C++ i bën rreth 300 herë më shpejt se Python.

## Struktura

```
egzekuto.py               kodi kryesor: një skedar për të tre rastet
rezultatet.py             shfaq rezultatin më të mirë për secilin rast
verifo.py                 verifikon zgjidhjet përfundimtare
main.py                   e njëjta gjë si egzekuto.py
reverse_cpp/
  reverse_solver.cpp      zgjidhja e kundërt dhe operatorët e riparimit (C++)
optimize_cpp/
  optimizer.cpp           optimizuesi (C++)
src/
  load_problem.py         ngarkimi i problemit
  scoring.py              evaluate(): fitness dhe numri i kubeve të sakta
  export_solution.py      ndërtimi i kromozomit
  solver_*.py, repair.py  zgjidhësit e hershëm (baseline)
solutions/
  {rasti}_final.json      zgjidhjet përfundimtare të egzekuto.py
  {rasti}_opt.json        rezultatet më të mira (optimizim më i gjatë)
  {rasti}_cpp.json, ISS_reverse_py.json   zgjidhjet e versioneve të mëparshme
  provat/                 rezultatet e provave të hershme
versionet_e_meparshme/    versionet para egzekuto.py, me parametra për secilin rast
provat/                   skriptet e provave të hershme
report/raporti.pdf        raporti i projektit
Challenge/                kodi dhe të dhënat zyrtare të ESA-s (të pandryshuara)
```

## Instalimi

```
pip install -r requirements.txt
```

Duhet edhe **g++** (në Windows: `winget install BrechtSanders.WinLibs.POSIX.UCRT`, pastaj `g++ --version`).
`egzekuto.py` i kompilon programet C++ vetë herën e parë.
