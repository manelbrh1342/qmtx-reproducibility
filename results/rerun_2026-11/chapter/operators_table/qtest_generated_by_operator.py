"""qtest mutants generated per operator on the 9 Part A circuits (default flags).
Run from the repo root with the qtest env: qtest/.venv/Scripts/python.exe <this> <out.json>"""
import sys, importlib, json
from collections import Counter
sys.path.insert(0, ".")
from qtest.mutants import generate_all_mutants
c = Counter()
for n in ["bell", "qrng", "ghz", "dj", "grover", "qft", "param", "vqc", "shor"]:
    c.update(m.operator for m in generate_all_mutants(importlib.import_module("bench.circuits_src." + n).build()))
json.dump(dict(c), open(sys.argv[1], "w"), indent=1); print(dict(c), sum(c.values()))
