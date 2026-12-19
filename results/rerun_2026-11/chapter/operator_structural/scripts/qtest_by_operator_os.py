"""Per-operator kills of qtest's executed mutants (duplicates removed, as the plugin does for non-behavioural tests)
for the weak/strong operator oracles and the loose structural oracle.
Usage: python qtest_by_operator_os.py <repo_root> <out.json>"""
import sys, importlib, json
from collections import defaultdict
from pathlib import Path
root = Path(sys.argv[1]); sys.path.insert(0, str(root))
from qiskit.quantum_info import Statevector
from qtest.mutants import generate_all_mutants
from qtest.mutant_filter import filter_mutants
from bench import common

def loose(ref, m):
    return m.num_qubits == ref.num_qubits and dict(m.count_ops()) == dict(ref.count_ops()) and m.depth() == ref.depth()

tot = defaultdict(lambda: defaultdict(int))
for c in ["bell", "qrng", "ghz", "dj", "grover", "qft", "param", "vqc", "shor"]:
    qc = importlib.import_module("bench.circuits_src." + c).build()
    kept = filter_mutants(qc, generate_all_mutants(qc, False), Statevector(qc), only_duplicates=True).kept
    for m in kept:
        t = tot[m.operator]; t["executed"] += 1
        for k in ("weak", "strong"):
            try:
                common.check_operator(c, k, m.circuit)
            except AssertionError:
                t["op_" + k] += 1
        t["loose"] += 0 if loose(qc, m.circuit) else 1
json.dump(tot, open(sys.argv[2], "w"), indent=1)
for o, t in sorted(tot.items()): print(o, dict(t))
print("TOTAL", {k: sum(t[k] for t in tot.values()) for k in ("executed", "op_weak", "op_strong", "loose")})
