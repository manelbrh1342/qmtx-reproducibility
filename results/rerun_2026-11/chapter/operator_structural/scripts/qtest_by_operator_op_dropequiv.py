"""Per-operator kills of qtest's executed mutants for the OPERATOR test, with the filter the plugin applies to operator tests since
the drop_equivalent change (duplicates AND mutants with exactly the original's unitary removed; global-phase mutants kept).
New file (the structural counts keep using qtest_by_operator_os.json, made with only_duplicates=True).
qtest is imported from C:\\Users\\MANEL1\\Desktop\\qtest (checked below).
Usage (comparison repo root, qtest venv): python <this file> <repo_root> <out.json>"""
import sys, importlib, json
from collections import defaultdict
from pathlib import Path
root = Path(sys.argv[1]); sys.path.insert(0, str(root))
sys.path.insert(0, r"C:\Users\MANEL1\Desktop\qtest")      # before the repo root: comparison (1)/qtest is only the venv folder (a namespace package)
import qtest
assert qtest.__file__.lower().startswith(r"c:\users\manel1\desktop\qtest"), qtest.__file__
from qiskit.quantum_info import Statevector
from qtest.mutants import generate_all_mutants
from qtest.mutant_filter import filter_mutants
from bench import common

tot = defaultdict(lambda: defaultdict(int))
for c in ["bell", "qrng", "ghz", "dj", "grover", "qft", "param", "vqc", "shor"]:
    qc = importlib.import_module("bench.circuits_src." + c).build()
    kept = filter_mutants(qc, generate_all_mutants(qc, False), Statevector(qc), only_duplicates=True, drop_equivalent=True).kept
    for m in kept:
        t = tot[m.operator]; t["executed"] += 1
        for k in ("weak", "strong"):
            try:
                common.check_operator(c, k, m.circuit)
            except AssertionError:
                t["op_" + k] += 1
json.dump(tot, open(sys.argv[2], "w"), indent=1)
for o, t in sorted(tot.items()): print(o, dict(t))
print("TOTAL", {k: sum(t[k] for t in tot.values()) for k in ("executed", "op_weak", "op_strong")})
