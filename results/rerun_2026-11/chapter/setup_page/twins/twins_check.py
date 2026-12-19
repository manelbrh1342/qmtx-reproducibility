"""Count twins (qtest's own rule, twin_groups) among the executed mutants of qtest, Muskit and QMutPy, Part A.
Twins here = mutants whose circuit DAG equals an earlier mutant's (exact duplicates included, for Muskit and QMutPy;
qtest's exact duplicates are already removed by its filter, so its 'distinct' = executed - twins).
Step 1 (Muskit env, from the repo root): for r in rep1 rep2 rep3: python results/rerun_2026-11/chapter/setup_page/twins/muskit_gen.py . results/rerun_2026-11/chapter/setup_page/twins/muskit_mutants $r
Step 2 (qtest env, from the repo root): python results/rerun_2026-11/chapter/setup_page/twins/twins_check.py results/rerun_2026-11/chapter/setup_page/twins
Output: twins_check.json. QMutPy mutants are rebuilt from the diffs in its saved strong-run logs (no tool is re-run)."""
import csv, glob, json, importlib, os, re, sys, types
sys.path.insert(0, "."); sys.path.insert(0, "qtest_src")
from qiskit.quantum_info import Statevector
from qtest.mutants import generate_all_mutants
from qtest.mutant_filter import filter_mutants, twin_groups

S = sys.argv[1]
import math
from qiskit import QuantumCircuit as _QC
# names removed in Qiskit 2.x that QMutPy (terra 0.24) can produce; same gates
for _a, _f in (("i", lambda self, q: self.id(q)), ("iden", lambda self, q: self.id(q)),
               ("u1", lambda self, l, q: self.p(l, q)), ("cu1", lambda self, l, c, t: self.cp(l, c, t)),
               ("u2", lambda self, f, l, q: self.u(math.pi / 2, f, l, q)), ("u3", lambda self, a, f, l, q: self.u(a, f, l, q))):
    if not hasattr(_QC, _a):
        setattr(_QC, _a, _f)
R = os.path.join("results", "rerun_2026-11")
CIRCS = ["bell", "qrng", "ghz", "dj", "grover", "qft", "param", "shor", "vqc"]


class M:
    def __init__(self, qc): self.circuit = qc


def ntwins(circs):
    g = twin_groups([M(c) for c in circs])
    return sum(1 for m, r in g.items() if m is not r)


# qtest: cross-check against the logs (515 behavioural, 668 operator)
qt = {"behavioural": [0, 0], "operator": [0, 0]}
for c in CIRCS:
    qc = importlib.import_module("bench.circuits_src." + c).build()
    for kind, od in (("behavioural", False), ("operator", True)):
        kept = filter_mutants(qc, generate_all_mutants(qc, False), Statevector(qc), only_duplicates=od).kept
        qt[kind][0] += len(kept); qt[kind][1] += ntwins([m.circuit for m in kept])
print("qtest executed, twins:", qt, flush=True)
OUT = {"qtest": qt, "Muskit": {}, "QMutPy": {}}


# Muskit: regenerated files (3 regenerations); executed = files that load (as run_muskit_bench.py)
def mload(p):
    ns = {}
    exec(open(p).read(), ns)
    q = ns["qc"]
    q.data = [i for i in q.data if i.operation.name not in ("measure", "barrier")]
    return q


for rep in sorted(os.listdir(os.path.join(S, "muskit_mutants"))):
    exe = tw = 0
    for c in CIRCS:
        circs = []
        for p in sorted(glob.glob(os.path.join(S, "muskit_mutants", rep, c, "*Mutations", "*.py"))):
            try:
                circs.append(mload(p))
            except Exception:
                pass
        exe += len(circs); tw += ntwins(circs)
    print("Muskit", rep, "executed", exe, "twins", tw, flush=True)
    OUT["Muskit"][rep] = [exe, tw]


# QMutPy: rebuild each executed mutant's source from the diff in the strong-run log
def blocks(txt):
    out = {}
    for b in re.split(r"\n\s+- \[#\s*", txt)[1:]:
        mid = b.split("]")[0].strip()
        lines = b.split("\n")
        diff = []
        for l in lines[2:]:
            if l.startswith("-----"):
                break
            m = re.match(r"^([+\- ])\s*(\d+):(.*)$", l)
            if m:
                diff.append((m.group(1), int(m.group(2)), m.group(3)[1:] if m.group(3).startswith(" ") else m.group(3)))
        out[mid] = diff
    return out


def rebuild(src, diff):
    olds = [n for k, n, _ in diff if k in " -"]
    lo, hi = min(olds), max(olds)
    frag = [t for k, _, t in diff if k in " +"]
    return src[:lo - 1] + frag + src[hi:]


for kind, logpat, csvf in (("behavioural", "%s_strong.txt", "behavioural_paired.csv"),
                           ("operator", os.path.join("operator", "%s_operator_strong.txt"), "operator_paired.csv")):
    rows = list(csv.DictReader(open(os.path.join(R, "partA_qmutpy_py37", csvf))))
    exe = tw = fail = 0
    for c in CIRCS:
        src = open(os.path.join("bench", "circuits_src", c + ".py")).read().split("\n")
        bl = blocks(open(os.path.join(R, "partA_qmutpy_py37", logpat % c), encoding="utf-8", errors="replace").read())
        circs = []
        for r in rows:
            if r["circuit"] != c or r["strong"] not in ("killed", "survived"):
                continue
            code = "\n".join(rebuild(src, bl[r["mutant"]]))
            mod = types.ModuleType("m"); mod.__dict__["__name__"] = "bench.circuits_src." + c
            try:
                exec(code, mod.__dict__)
                circs.append(mod.build())
            except Exception as e:
                fail += 1
        exe += len(circs); tw += ntwins(circs)
    print("QMutPy", kind, "executed rebuilt", exe, "rebuild failures", fail, "twins", tw, flush=True)
    OUT["QMutPy"][kind] = [exe, tw, fail]

json.dump(OUT, open(os.path.join(S, "twins_check.json"), "w"), indent=1)
print(OUT)
