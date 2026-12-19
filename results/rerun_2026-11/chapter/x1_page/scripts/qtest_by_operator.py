"""Per-operator weak-oracle kills for qtest's executed mutants, using qtest's own
generation and filter (same calls as plugin.py, default flags).
Usage: python qtest_by_operator.py <repo_root> <out.json>"""
import sys, importlib
from collections import defaultdict
from pathlib import Path
root = Path(sys.argv[1]); sys.path.insert(0, str(root))
from qiskit.quantum_info import Statevector
from qtest.mutants import generate_all_mutants
from qtest.mutant_filter import filter_mutants
from bench import common

tot = defaultdict(lambda: [0, 0])
for c in ["bell", "qrng", "ghz", "dj", "grover", "qft", "param", "vqc", "shor"]:
    qc = importlib.import_module("bench.circuits_src." + c).build()
    kept = filter_mutants(qc, generate_all_mutants(qc, False), Statevector(qc)).kept
    per = defaultdict(lambda: [0, 0])
    for m in kept:
        try:
            common.check(c, "weak", m.circuit); k = 0
        except AssertionError:
            k = 1
        per[m.operator][0] += 1; per[m.operator][1] += k
        tot[m.operator][0] += 1; tot[m.operator][1] += k
    print(c, sum(v[0] for v in per.values()), sum(v[1] for v in per.values()),
          {o: "%d/%d" % (v[1], v[0]) for o, v in sorted(per.items())})
print("TOTAL", {o: "%d/%d" % (v[1], v[0]) for o, v in sorted(tot.items())})
import json; json.dump({o: dict(executed=v[0], killed=v[1]) for o, v in tot.items()}, open(sys.argv[2], "w"), indent=1)
