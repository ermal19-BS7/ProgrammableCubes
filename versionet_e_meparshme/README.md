# Versionet e meparshme

Keto jane versionet para `egzekuto.py`, me parametra te zgjedhur me dore per secilin rast.
Mbahen per te treguar zhvillimin e projektit; `egzekuto.py` nuk varet prej tyre.

- `reverse_solver.py` + `run_reverse.py`: zgjidhja e kundert ne Python per ISS (seed 135)
- `run_cpp.py`: zgjidhja e kundert ne C++ per JWST (evikimi i kubit 213) dhe Enterprise (7 faza)
- `run_optimize.py`: optimizuesi, i ekzekutuar vecmas mbi nje zgjidhje te gatshme

Ekzekutohen nga rrenja e projektit, p.sh.:

    python versionet_e_meparshme/run_cpp.py --case JWST
    python versionet_e_meparshme/run_optimize.py --case ISS
