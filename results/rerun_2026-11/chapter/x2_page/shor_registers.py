"""Shor, behavioural test, weak oracle: qtest's executed insertions split by the register they act on
(counting = qubits 0-3, read by the weak oracle; work = qubits 4-7, never read by it), with weak-oracle kills.
Run from the repo root (qtest env, a few minutes): python results/rerun_2026-11/chapter/x2_page/shor_registers.py
Output: results/rerun_2026-11/chapter/x2_page/shor_registers.json  {"counting": [executed, killed], "work": [...],
        "counting01": [...], "counting23": [...]}  (counting split by the qubit the inserted gate acts on)"""
import importlib, json, os, sys
sys.path.insert(0, "."); sys.path.insert(0, "qtest_src")
from qiskit.quantum_info import Statevector
from qtest.mutants import generate_all_mutants
from qtest.mutant_filter import filter_mutants
from bench import common
qc = importlib.import_module("bench.circuits_src.shor").build()
orig = [(x.operation.name, tuple(qc.find_bit(q).index for q in x.qubits)) for x in qc.data]
out = {"counting": [0, 0], "work": [0, 0], "counting01": [0, 0], "counting23": [0, 0]}
for m in filter_mutants(qc, generate_all_mutants(qc, False), Statevector(qc), only_duplicates=False).kept:
    if m.operator != "gate_insertion":
        continue
    g = [(x.operation.name, tuple(m.circuit.find_bit(q).index for q in x.qubits)) for x in m.circuit.data]
    pos = next(i for i in range(len(g)) if i >= len(orig) or g[i] != orig[i])
    qs = g[pos][1]
    assert all(q < 4 for q in qs) or all(q >= 4 for q in qs)
    assert len(qs) == 1                                   # qtest inserts single-qubit gates only
    keys = ["counting", "counting01" if qs[0] < 2 else "counting23"] if qs[0] < 4 else ["work"]
    try:
        common.check("shor", "weak", m.circuit); k = 0
    except AssertionError:
        k = 1
    for key in keys:
        out[key][0] += 1; out[key][1] += k
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "shor_registers.json"), "w"))
print(out)
