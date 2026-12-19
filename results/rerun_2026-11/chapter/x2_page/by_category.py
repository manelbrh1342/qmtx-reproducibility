"""Weak-oracle kills per circuit, tool and kind of mutation (I = inserted gate, DR = every other mutation: deletions,
replacements and, for qtest, qubit swaps, angle changes and control flips), behavioural and operator test cases.
qtest: its executed mutants (behavioural: full filter; operator: duplicates only) judged again by bench.common.
Muskit: seed-0 CSVs. QMutPy: Python 3.7 paired CSVs. Totals are checked against Tables X.2a/X.2b by make_x2_page.py.
Run from the repo root (qtest env, about 25 minutes): python results/rerun_2026-11/chapter/x2_page/by_category.py
Output: results/rerun_2026-11/chapter/x2_page/by_category.json  {"<circuit>|<beh|op>|<tool>|<I|DR>": [executed, weak kills]}"""
import sys, importlib, csv, json
sys.path.insert(0, "."); sys.path.insert(0, "qtest_src")
from qiskit.quantum_info import Statevector
from qtest.mutants import generate_all_mutants
from qtest.mutant_filter import filter_mutants
from bench import common
R = "results/rerun_2026-11/"
C = ["bell","qrng","ghz","dj","grover","qft","param","shor","vqc"]
def k(f,*a):
    try: f(*a); return 0
    except AssertionError: return 1
out = {}
for c in C:
    qc = importlib.import_module("bench.circuits_src."+c).build()
    for suite, od in (("beh", False), ("op", True)):
        kept = filter_mutants(qc, generate_all_mutants(qc, False), Statevector(qc), only_duplicates=od).kept
        for m in kept:
            cat = "I" if m.operator == "gate_insertion" else "DR"
            f = common.check if suite == "beh" else common.check_operator
            d = out.setdefault((c, suite, "qtest", cat), [0, 0]); d[0] += 1; d[1] += k(f, c, "weak", m.circuit)
mk = {"beh": R+"chapter/x1_page/inputs/muskit_paired_seed0.csv", "op": R+"partA_operator/muskit/muskit_operator_seed0.csv"}
for s, p in mk.items():
    for r in csv.DictReader(open(p)):
        if r["weak"] not in ("killed", "survived"): continue
        d = out.setdefault((r["circuit"], s, "Muskit", "I" if r["cat"] == "Add" else "DR"), [0, 0]); d[0] += 1; d[1] += r["weak"] == "killed"
for s, p in (("beh", "behavioural"), ("op", "operator")):
    for r in csv.DictReader(open(R+"partA_qmutpy_py37/%s_paired.csv" % p)):
        if r["strong"] not in ("killed", "survived"): continue
        d = out.setdefault((r["circuit"], s, "QMutPy", "I" if r["op"] in ("QGI","QMI") else "DR"), [0, 0]); d[0] += 1; d[1] += r["weak"] == "killed"
json.dump({"|".join(k): v for k, v in sorted(out.items())}, open(R + "chapter/x2_page/by_category.json", "w"), indent=0)
for s in ("beh","op"):
    print("==", s, "  per tool: total kills/exe | insertions kills/exe | del+repl kills/exe")
    for c in C:
        line = []
        for t in ("qtest","Muskit","QMutPy"):
            I = out.get((c,s,t,"I"),[0,0]); D = out.get((c,s,t,"DR"),[0,0])
            line.append("%s %d/%d I %d/%d DR %d/%d" % (t, I[1]+D[1], I[0]+D[0], I[1], I[0], D[1], D[0]))
        print(c.ljust(7), " | ".join(line))
