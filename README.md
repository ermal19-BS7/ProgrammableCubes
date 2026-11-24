# Programmable Cubes (ESA SpOC 3, Challenge 3)

Projekt në lëndën **Dizajni dhe Analiza e Algoritmeve**. Zgjidhim sfidën
Programmable Cubes të ESA-s (Space Optimisation Competition 3):
një grup kubesh që lëvizin duke u rrotulluar rreth njëri-tjetrit duhet të shndërrohet nga një
konfigurim fillestar në një formë objektiv (ISS, JWST, Enterprise), duke e mbajtur grupin të lidhur
gjatë gjithë kohës.

## Rezultatet

Të tre rastet zgjidhen 100% (çdo kub në vendin dhe tipin e duhur) dhe e kalojnë pragun **fitness ≤ -0.9**.
Vlerat janë llogaritur me vlerësuesin zyrtar të ESA-s (`Challenge/programmable_cubes_UDP.py`).

| Rasti | Kube | Kube të sakta | Komanda | Fitness | Gjuha | Koha |
|---|---|---|---|---|---|---|
| ISS | 148 | 148 / 148 | 830 | **-0.9819** | Python | ~10-20 s |
| JWST | 643 | 643 / 643 | 5 444 | **-0.9741** | C++ | ~1-3 min |
| Enterprise | 1 472 | 1 472 / 1 472 | 22 331 | **-0.9678** | C++ | ~2 orë |

Si krahasim (baseline), zgjidhësi i parë greedy që i lëviz kubet nga fillimi drejt objektivit
arriti vetëm -0.85 (ISS), -0.59 (JWST) dhe -0.71 (Enterprise).

## Formula e vlerësimit

```
score   = 0.9 · C/N + 0.1 · (1 − L/Lmax)
fitness = −(score − offset) / (1 − offset)
```

- `C/N`: pjesa e kubeve në vendin e duhur (90% e pikëve)
- `L/Lmax`: numri i komandave të përdorura ndaj maksimumit (10% e pikëve)
- `offset`: vlera e konfigurimit fillestar pa asnjë lëvizje, që "mos lëviz asgjë" të japë 0

-1 është rezultati më i mirë i mundshëm. Parametrat e secilit rast janë te `Challenge/problems/*.json`.

## Algoritmi

**Heuristikë greedy ndërtuese me BFS, e zbatuar në problemin e kundërt.**

1. **Problemi i kundërt (backward search).** Konfigurimi fillestar është i hollë (si pemë), ndërsa
   objektivi është i dendur. Përpara kubet bllokohen në formën e dendur, prandaj e zgjidhim problemin
   mbrapsht: nisemi nga objektivi dhe i shpërndajmë kubet drejt konfigurimit fillestar. Çdo lëvizje
   `m` ka të kundërtën `m XOR 1`, kështu që lista e komandave kthehet mbrapsht dhe del zgjidhja e vërtetë.
2. **BFS për çdo kub.** Për një kub gjejmë rrugën më të shkurtër të lejuar drejt një vendi të lirë të
   tipit të tij; kubet e tjerë qëndrojnë në vend. Një lëvizje lejohet vetëm nëse grupi mbetet i lidhur.
3. **Greedy me renditje.** Kubet vendosen një nga një. Së pari mbushen vendet që lidhen me më shumë
   pjesë të ndërtuara tashmë (`conn`), që forma të mos lërë vrima.
4. **Riparim lokal (destroy and repair)** për kubet që ngecin:
   - **dig**: heq përkohësisht deri në 4 kube përreth, e nxjerr kubin e ngecur dhe i kthen të tjerët;
     nëse dështon, kthehet në gjendjen e ruajtur (rollback);
   - **evikim**: heq kubet e sakta rreth vendeve të lira dhe e rindërton atë pjesë;
   - **urë**: kur një kub është i vetmi lidhës i një dege (pikë prerjeje), kube të tjerë krijojnë
     një lidhje alternative që ai të lirohet.
5. **Fix-up nga fillimi** (vetëm Enterprise): kubet e fundit (7) rregullohen me një plan të vogël
   përpara (1 716 komanda), që ekzekutohet para planit kryesor të kthyer mbrapsht.

| Rasti | Çfarë përdoret |
|---|---|
| ISS | hapat 1-3 |
| JWST | hapat 1-4 (dig + evikimi i kubit 213) |
| Enterprise | hapat 1-5, në 7 faza (shih `CONFIG` te `run_cpp.py`) |

C++ përdoret vetëm për shpejtësi: kontrollet e lëvizjeve bëhen miliona herë dhe C++ i bën rreth
300 herë më shpejt se Python. Logjika është e njëjtë me `reverse_solver.py`.

## Struktura

```
main.py                 pika hyrëse: ekzekuton algoritmin për rastin e zgjedhur
reverse_solver.py       algoritmi në Python (ISS)
run_reverse.py          ekzekuton ISS (seed 135)
reverse_cpp/
  reverse_solver.cpp    algoritmi në C++ (JWST, Enterprise) me operatorët e riparimit
run_cpp.py              kompilon dhe ekzekuton C++, kthen komandat, i verifikon
verifo.py               verifikon zgjidhjet e ruajtura me vlerësuesin zyrtar
export_esa.py           i kthen zgjidhjet në formatin e dorëzimit të ESA-s
src/
  load_problem.py       ngarkimi i problemit
  scoring.py            evaluate(): fitness dhe numri i kubeve të sakta
  export_solution.py    ndërtimi i kromozomit
  solver_*.py, repair.py  zgjidhësit e hershëm (baseline)
solutions/
  ISS_reverse_py.json, JWST_cpp.json, Enterprise_cpp.json   zgjidhjet përfundimtare
  esa/*_submission.json skedarët për dorëzim te ESA
  të tjerët             rezultatet e provave të hershme
provat/                 skriptet e provave të hershme (shih provat/README.md)
Challenge/              kodi dhe të dhënat zyrtare të ESA-s (të pandryshuara)
```

## Instalimi

```
pip install -r requirements.txt
```

Për JWST dhe Enterprise duhet edhe **g++**. Në Windows:

```
winget install BrechtSanders.WinLibs.POSIX.UCRT
g++ --version
```

`run_cpp.py` e kompilon `reverse_cpp/reverse_solver.cpp` vetë herën e parë.

## Ekzekutimi

Gjen zgjidhjen nga e para dhe e ruan te `solutions/`:

```
python main.py --case ISS
python main.py --case JWST
python main.py --case Enterprise
```

Enterprise ekzekutohet në 7 faza. Rezultatet e ndërmjetme ruhen te `reverse_cpp/work/`, kështu që
nëse ndërpritet, ekzekutimi i radhës vazhdon nga faza e fundit. Për ta nisur nga e para:

```
python run_cpp.py --case Enterprise --fresh
```

Verifikon zgjidhjet e ruajtura (disa sekonda):

```
python verifo.py
python verifo.py --case JWST
```

Krijon skedarët për dorëzim te [optimize.esa.int](https://optimize.esa.int/submit):

```
python export_esa.py
```

## Zhvillimi

Fillimisht u provuan zgjidhës që i lëvizin kubet përpara (greedy, sweep, hybrid, IDA*, LNS).
Ata ngecnin kur forma objektiv bëhej e dendur dhe nuk e kaluan -0.9 (më i miri: ISS -0.9421).
Kalimi te problemi i kundërt e zgjidhi ISS-in, ndërsa JWST dhe Enterprise kërkuan operatorët e
riparimit. Kodi i këtyre provave është te `provat/` dhe `src/solver_*.py`.
