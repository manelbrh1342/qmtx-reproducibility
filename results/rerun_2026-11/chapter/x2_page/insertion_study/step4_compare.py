"""qtest env. Compare qtest's insertion mutants with Muskit's (seed 0, step 1) and QMutPy's (Python 3.7 runs, step 3),
place by place (place = position in the circuit's instruction list), under the 4 oracles (behavioural strong/weak =
bench.common.check, operator strong/weak = bench.common.check_operator). Muskit's and QMutPy's mutants are rebuilt and
must reproduce their saved verdicts (QMutPy: the oracles of the run they come from).
Usage: python step4_compare.py <repo_root> <this_dir>   ->  step4_output.txt, step4_summary.json"""
import sys, json, csv, importlib
from collections import Counter, defaultdict
root, S = sys.argv[1], sys.argv[2]
sys.path.insert(0, root)
from qiskit import QuantumCircuit
from qiskit.circuit.library import get_standard_gate_name_mapping
from qiskit.quantum_info import Operator
from bench import common
from qtest.mutants import gate_insertion_mutants

GM = get_standard_gate_name_mapping()
R = root + "/results/rerun_2026-11/"
beh = {(r["circuit"], r["file"]): r for r in csv.DictReader(open(R + "chapter/x1_page/inputs/muskit_paired_seed0.csv"))}
opr = {(r["circuit"], r["file"]): r for r in csv.DictReader(open(R + "partA_operator/muskit/muskit_operator_seed0.csv"))}
MK = json.load(open(S + "/muskit_add.json"))
QM = json.load(open(S + "/qmutpy_add.json"))
import numpy as np
from qiskit.circuit.library import UnitaryGate
ORAC = ["beh_strong", "beh_weak", "op_strong", "op_weak"]

def verdicts(name, qc):
    out = {}
    for o in ORAC:
        f = common.check if o.startswith("beh") else common.check_operator
        try:
            f(name, o.split("_")[1], qc); out[o] = "survived"
        except AssertionError:
            out[o] = "killed"
    return out

def sig(qc):
    return [(i.operation.name, tuple(qc.find_bit(q).index for q in i.qubits), tuple(float(x) for x in i.operation.params)) for i in qc.data]

def local_op(n, gate, qubits):
    c = QuantumCircuit(n); c.append(gate, list(qubits)); return Operator(c)

T = Counter(); POS = Counter(); EXAMPLES = defaultdict(list); EXAMPLES_QM = defaultdict(list); PERC = {}
for name in ["bell", "qrng", "ghz", "dj", "grover", "qft", "param", "shor", "vqc"]:
    orig = importlib.import_module("bench.circuits_src." + name).build()
    n, so = orig.num_qubits, sig(orig)
    # qtest insertions
    q = []
    for m in gate_insertion_mutants(orig):
        qc = m.circuit; s = sig(qc)
        i = next((k for k in range(len(so)) if s[k] != so[k]), len(so))
        assert s[:i] + s[i + 1:] == so
        ins = qc.data[i]
        q.append(dict(pos=i, gate=ins.operation, qubits=s[i][1], v=verdicts(name, qc)))
    # Muskit insertions, rebuilt
    mk = []
    for key, d in MK.items():
        c, fn = key.split("/")
        if c != name:
            continue
        if d is None:
            assert beh[(c, fn)]["strong"] == "error"; continue
        g = GM[d["gate"]]
        g = type(g)(*d["params"]) if d["params"] else g
        qc = orig.copy(); qc.data.insert(d["pos"], qc.data[0].replace(operation=g, qubits=[qc.qubits[k] for k in d["qubits"]], clbits=()))
        v = verdicts(name, qc)
        assert (v["beh_strong"], v["beh_weak"]) == (beh[(c, fn)]["strong"], beh[(c, fn)]["weak"]), (key, v, beh[(c, fn)])
        assert (v["op_strong"], v["op_weak"]) == (opr[(c, fn)]["strong"], opr[(c, fn)]["weak"]), (key, v)
        lo = local_op(n, g, d["qubits"])
        ident = lo.equiv(Operator(QuantumCircuit(n)))
        same = [x for x in q if x["pos"] == d["pos"] and lo.equiv(local_op(n, x["gate"], x["qubits"]))]
        mk.append(dict(pos=d["pos"], v=v, ident=ident, same=bool(same), desc="%s%s on q%s" % (d["gate"], tuple(round(p, 3) for p in d["params"]) or "", list(d["qubits"]))))
    # QMutPy insertions (QGI), rebuilt from their matrices
    qm = []
    for d in QM:
        if d["circuit"] != name:
            continue
        qc = orig.copy()
        for j, (ins, mat) in enumerate(zip(d["inserted"], d["matrices"])):
            g = UnitaryGate(np.array([[complex(a, b) for a, b in row] for row in mat]), label=ins[0])
            qc.data.insert(d["pos"] + j, qc.data[0].replace(operation=g, qubits=[qc.qubits[k] for k in ins[1]], clbits=()))
        v = verdicts(name, qc)
        o = "beh" if d["suite"] == "behavioural" else "op"
        assert (v[o + "_strong"], v[o + "_weak"]) == (d["strong"], d["weak"]), (name, d["suite"], d["mutant"], v)
        qm.append(dict(pos=d["pos"], v=v, desc="%s%s on q%s" % (d["inserted"][0][0], tuple(round(p, 3) for p in d["inserted"][0][2]) or "",
                                                                 sorted({k for ins in d["inserted"] for k in ins[1]}))))
    T["qm"] += len(qm)
    T["mk"] += len(mk); T["q"] += len(q)
    T["mk_ident"] += sum(x["ident"] for x in mk); T["mk_same"] += sum(x["same"] and not x["ident"] for x in mk)
    PERC[name] = (len(mk), len(q))
    positions = sorted({x["pos"] for x in mk} | {x["pos"] for x in q} | {x["pos"] for x in qm})
    for o in ORAC:
        T["mk_killed_" + o] += sum(x["v"][o] == "killed" for x in mk)
        T["q_killed_" + o] += sum(x["v"][o] == "killed" for x in q)
        T["qm_killed_" + o] += sum(x["v"][o] == "killed" for x in qm)
        for p in positions:
            km = [x for x in mk if x["pos"] == p and x["v"][o] == "killed"]
            kq = [x for x in q if x["pos"] == p and x["v"][o] == "killed"]
            POS[(o, "both")] += bool(km) and bool(kq)
            POS[(o, "mk_only")] += bool(km) and not kq
            POS[(o, "q_only")] += bool(kq) and not km
            POS[(o, "none")] += not km and not kq
            kqm = [x for x in qm if x["pos"] == p and x["v"][o] == "killed"]
            POS[(o, "qm_only")] += bool(kqm) and not kq
            POS[(o, "qm_both")] += bool(kqm) and bool(kq)
            if km and not kq:
                EXAMPLES[o].append((name, p, [x["desc"] for x in km][:3]))
            if kqm and not kq:
                EXAMPLES_QM[o].append((name, p, sorted({x["desc"] for x in kqm})[:3]))
        # mutant level: Muskit kills at positions where qtest kills nothing
        T["mk_kill_uncovered_" + o] += sum(1 for x in mk if x["v"][o] == "killed" and not any(y["pos"] == x["pos"] and y["v"][o] == "killed" for y in q))
        T["qm_kill_uncovered_" + o] += sum(1 for x in qm if x["v"][o] == "killed" and not any(y["pos"] == x["pos"] and y["v"][o] == "killed" for y in q))
print("qtest insertions:", T["q"], "| Muskit executed insertions:", T["mk"], "| QMutPy executed insertions (both runs):", T["qm"])
summary = {"places": None, "qtest": T["q"], "muskit": T["mk"], "qmutpy": T["qm"], "oracles": {}}
for o in ORAC:
    n_places = POS[(o, "both")] + POS[(o, "mk_only")] + POS[(o, "q_only")] + POS[(o, "none")]
    summary["places"] = n_places
    summary["oracles"][o] = dict(muskit_only_places=POS[(o, "mk_only")], qmutpy_only_places=POS[(o, "qm_only")],
                                 muskit_only=[list(e) for e in EXAMPLES[o]], qmutpy_only=[list(e) for e in EXAMPLES_QM[o]],
                                 killed=dict(qtest=T["q_killed_" + o], muskit=T["mk_killed_" + o], qmutpy=T["qm_killed_" + o]))
    print("%-10s places %d | killed: qtest %d/%d, Muskit %d/%d, QMutPy %d/%d | places where Muskit kills and qtest nothing: %d, "
          "where QMutPy kills and qtest nothing: %d" % (o, n_places, T["q_killed_" + o], T["q"], T["mk_killed_" + o], T["mk"],
          T["qm_killed_" + o], T["qm"], POS[(o, "mk_only")], POS[(o, "qm_only")]))
    for e in EXAMPLES[o]:
        print("    Muskit-only:", e)
    for e in EXAMPLES_QM[o]:
        print("    QMutPy-only:", e)
json.dump(summary, open(S + "/step4_summary.json", "w"), indent=1)
