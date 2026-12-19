"""Operator test, weak oracle: qtest's executed mutants (duplicates removed) per circuit and kind of mutation, with the
inserted gate named (ins_x, ins_cz, ...), and how many the weak oracle kills.
Run from the repo root (qtest env, a few minutes): python results/rerun_2026-11/chapter/x2_page/op_by_gate.py
Output: results/rerun_2026-11/chapter/x2_page/op_by_gate.json  {"<circuit>": {"<kind>": [executed, killed]}}"""
import importlib, json, os, sys
from collections import Counter
sys.path.insert(0, "."); sys.path.insert(0, "qtest_src")
from qiskit.quantum_info import Statevector
from qtest.mutants import generate_all_mutants
from qtest.mutant_filter import filter_mutants
from bench import common
out = {}
for c in ["bell", "qrng", "ghz", "dj", "grover", "qft", "param", "shor", "vqc"]:
    qc = importlib.import_module("bench.circuits_src." + c).build()
    d = out[c] = {}
    for m in filter_mutants(qc, generate_all_mutants(qc, False), Statevector(qc), only_duplicates=True).kept:
        if m.operator == "gate_insertion":
            key = "ins_" + "+".join((Counter(i.operation.name for i in m.circuit.data) - Counter(i.operation.name for i in qc.data)).elements())
        else:
            key = m.operator
        r = d.setdefault(key, [0, 0]); r[0] += 1
        try:
            common.check_operator(c, "weak", m.circuit)
        except AssertionError:
            r[1] += 1
    print(c, d, flush=True)
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "op_by_gate.json"), "w"), indent=0)
