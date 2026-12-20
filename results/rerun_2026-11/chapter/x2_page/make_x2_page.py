"""Builds x2_page.pdf: section X.2 (results per circuit): behavioural and operator test cases per circuit (tables,
figures) and structural test cases per circuit (table, figures), all three laid out the same way. Same counting as x1_page.pdf and operator_structural.pdf:
Muskit on ONE generation (seed 0) judged by both oracles; QMutPy on Python 3.7, its strong run's mutants judged by both
oracles (paired), crashing mutants counted as invalid.
Every number is read from saved files:
  behavioural: partA/qtest/<circuit>_{strong,weak}.txt,
               x1_page/inputs/muskit_paired_seed0.csv, partA_qmutpy_py37/behavioural_paired.csv
  operator:    rerun_2026-12_dropequiv/operator/*.txt (qtest, after drop_equivalent; op_update.py), partA_operator/muskit/muskit_operator_seed0.csv,
               partA_qmutpy_py37/operator_paired.csv
  time:        x3_time/{runs,runs_s2,runs_ops,runs_ops_s2}/runs.jsonl, the runs of X.3 (qtest operator runs: rerun_2026-12_dropequiv/timing, op_update.py): median of 6 runs (2 sessions x 3),
               strong oracle (exact for structural); fixed-cost range from the zero-mutant runs of the same sessions
  structural:  partA_structural/counts.jsonl (counts: repetition 1; qtest,
               Muskit), partA_qmutpy_py37/structural_paired.csv
Run: python results/rerun_2026-11/chapter/x2_page/make_x2_page.py   (needs matplotlib and Chrome)"""
import csv, json, os, re, statistics, subprocess, sys
from html import escape as htmlesc
from collections import Counter
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, ROOT)
from bench.parse_results import PARSERS
sys.path.insert(0, os.path.dirname(HERE))
import op_update          # qtest operator results after drop_equivalent (2026-12-18 rerun)

R = os.path.join(ROOT, "results", "rerun_2026-11")
A = os.path.join(R, "partA")
OP = os.path.join(R, "partA_operator")
X1IN = os.path.join(R, "chapter", "x1_page", "inputs")
FIG = os.path.join(HERE, "figures")
os.makedirs(FIG, exist_ok=True)
CIRCS = ["bell", "qrng", "ghz", "dj", "grover", "qft", "param", "shor", "vqc"]          # v4 order
NAME = {"bell": "Bell", "qrng": "QRNG", "ghz": "GHZ", "dj": "Deutsch-Jozsa", "grover": "Grover", "qft": "QFT",
        "param": "Parameterized", "shor": "Shor", "vqc": "VQC"}
QUBITS = {"bell": 2, "qrng": 3, "ghz": 3, "dj": 3, "grover": 2, "qft": 3, "param": 1, "shor": 8, "vqc": 4}
TOOLS = ["qtest", "Muskit", "QMutPy"]
TC = {"qtest": "#2b6cb0", "Muskit": "#dd883d", "QMutPy": "#7a68b3"}      # as in x1_page
ORACLES = ("strong", "weak")


def pct(n, d):
    return 100.0 * n / d if d else float("nan")


# QMutPy, Python 3.7, paired verdicts (pair_oracles.py); "crash" = the circuit fails to build (e.g. cz(0.5, 0)): invalid
Q37 = os.path.join(R, "partA_qmutpy_py37")
QP = {suite: list(csv.DictReader(open(os.path.join(Q37, "%s_paired.csv" % suite)))) for suite in ("behavioural", "operator", "structural")}

# time: the runs of X.3 (x3_time), so X.2 and X.3 show the same times. Each cell: 6 runs (2 sessions x 3), all checked
# by the timing scripts (mutant counts reproduced); real = the tool's command, null = the same command with zero mutants
X3 = os.path.join(R, "x3_time")
X3R = {}
for _f in ("runs", "runs_s2", "runs_ops", "runs_ops_s2"):
    for _l in open(os.path.join(X3, _f, "runs.jsonl")):
        _r = json.loads(_l)
        assert _r["ok"], _r["file"]
        if (_r.get("test"), _r["tool"]) == ("operator", "qtest"):
            continue                    # replaced below by the runs after drop_equivalent
        X3R.setdefault((_r.get("test", "behavioural"), _r["tool"], _r["circuit"], _r["oracle"], _r["mode"]), []).append(_r["seconds"])
for _f in ("runs_ops", "runs_ops_s2"):          # qtest operator runs of 2026-12-18 (session 1 -> runs_ops, session 2 -> runs_ops_s2)
    for _r in op_update.new_runs(_f):
        assert _r["ok"] and (_r["test"], _r["tool"]) == ("operator", "qtest"), _r["file"]
        X3R.setdefault(("operator", "qtest", _r["circuit"], _r["oracle"], _r["mode"]), []).append(_r["seconds"])
X3KEY = {"qtest": "qtest", "Muskit": "muskit", "QMutPy": "qmutpy37"}
FIRST = {"behavioural": "strong", "operator": "strong", "structural": "exact"}


LOOSE = {"behavioural": "weak", "operator": "weak", "structural": "loose"}


def x3t(kind, tool, c, mode="real", oracle=None):
    rs = X3R[(kind, X3KEY[tool], c, oracle or FIRST[kind], mode)]
    assert len(rs) == 6, (kind, tool, c, mode, len(rs))
    return statistics.median(rs)


def fixed_range(kind):
    """Range of the fixed cost F over tools, circuits and both oracles: the same range X.3 prints."""
    v = [x3t(kind, t, c, "null", o) for t in ("qtest", "Muskit", "QMutPy") for c in CIRCS for o in (FIRST[kind], LOOSE[kind])
         if not (kind == "structural" and t == "Muskit" and c == "shor")]
    return min(v), max(v)



def qmutpy(suite, c):
    rows = [r for r in QP[suite] if r["circuit"] == c]
    inc = sum(r["strong"] == "incompetent" for r in rows)
    crash = sum(r["strong"] == "crash" for r in rows)
    return dict(gen=len(rows), inv=inc + crash, inc=inc, crash=crash, filt=0, exe=len(rows) - inc - crash,
                strong=sum(r["strong"] == "killed" for r in rows), weak=sum(r["weak"] == "killed" for r in rows),
                t=x3t(suite, "QMutPy", c))

def parsed(tool, c, k):
    return PARSERS[tool](open(os.path.join(A, tool, "%s_%s.txt" % (c, k)), encoding="utf-8", errors="replace").read())


mk_rows = list(csv.DictReader(open(os.path.join(X1IN, "muskit_paired_seed0.csv"))))
BEH = {}
for c in CIRCS:
    s, w = parsed("qtest", c, "strong"), parsed("qtest", c, "weak")
    assert s["executed"] == w["executed"]
    BEH[(c, "qtest")] = dict(gen=s["generated"], inv=0, filt=s["filtered"], exe=s["executed"], strong=s["killed"], weak=w["killed"],
                             t=x3t("behavioural", "qtest", c))
    ok = [r for r in mk_rows if r["circuit"] == c and r["strong"] != "error"]
    allc = [r for r in mk_rows if r["circuit"] == c]
    BEH[(c, "Muskit")] = dict(gen=len(allc), inv=len(allc) - len(ok), filt=0, exe=len(ok),
                              strong=sum(r["strong"] == "killed" for r in ok), weak=sum(r["weak"] == "killed" for r in ok),
                              t=x3t("behavioural", "Muskit", c))
    BEH[(c, "QMutPy")] = qmutpy("behavioural", c)
# totals must equal the revised X.1 (results_all_tests.pdf)
tot = lambda D, tool, key: sum(D[(c, tool)][key] for c in CIRCS)
assert [tot(BEH, "qtest", k) for k in ("gen", "filt", "exe", "strong", "weak")] == [2044, 435, 1609, 1609, 440]
assert [tot(BEH, "Muskit", k) for k in ("gen", "inv", "exe", "strong", "weak")] == [2000, 57, 1943, 1320, 314]
assert [tot(BEH, "QMutPy", k) for k in ("gen", "inv", "exe", "strong", "weak")] == [1209, 243, 966, 757, 224]

hdr = re.compile(r"^\s+- \[#\s*(\d+)\] (\w+) ")
plus = re.compile(r"^\+\s*(\d+): ?(.*)$")


def qtest_op(c, k):
    s = open(op_update.op_txt(c, k), encoding="utf-8", errors="replace").read()
    g = lambda pat: int(re.search(pat, s).group(1))
    return dict(gen=g(r"Total Generated\s*:\s*(\d+)"), filt=g(r"Filtered Out \(Pre-Oracle\)\s*:\s*(\d+)"),
                exe=g(r"Executed Mutants\s*:\s*(\d+)"), kil=g(r"Killed Mutants\s*:\s*(\d+)"))


mko = list(csv.DictReader(open(os.path.join(OP, "muskit", "muskit_operator_seed0.csv"))))
OPR = {}
for c in CIRCS:
    s, w = qtest_op(c, "strong"), qtest_op(c, "weak")
    assert (s["gen"], s["filt"], s["exe"]) == (w["gen"], w["filt"], w["exe"])
    OPR[(c, "qtest")] = dict(gen=s["gen"], inv=0, filt=s["filt"], exe=s["exe"], strong=s["kil"], weak=w["kil"])
    allc = [r for r in mko if r["circuit"] == c]
    ok = [r for r in allc if r["strong"] != "error"]
    OPR[(c, "Muskit")] = dict(gen=len(allc), inv=len(allc) - len(ok), filt=0, exe=len(ok),
                              strong=sum(r["strong"] == "killed" for r in ok), weak=sum(r["weak"] == "killed" for r in ok))
    OPR[(c, "QMutPy")] = qmutpy("operator", c)
for c in CIRCS:
    for t in ("qtest", "Muskit"):
        OPR[(c, t)]["t"] = x3t("operator", t, c)
# totals must equal the operator table of results_all_tests.pdf (QMutPy: crashes excluded)
assert [tot(OPR, "qtest", k) for k in ("gen", "filt", "exe", "strong", "weak")] == [2044, 47, 1997, 1992, 1263]
assert [tot(OPR, "Muskit", k) for k in ("gen", "inv", "exe", "strong", "weak")] == [2000, 57, 1943, 1744, 1093]
assert [tot(OPR, "QMutPy", k) for k in ("gen", "inv", "exe", "strong", "weak")] == [1209, 243, 966, 881, 649]

ST = {}
for line in open(os.path.join(R, "partA_structural", "counts.jsonl")):
    r = json.loads(line)
    tool, c, v, rep = r["key"].split("|")
    v = v.replace("structural_", "")
    if r["status"] != "finished":
        continue
    if rep == "1":
        ST[(tool, c, v)] = r["counts"]
STR = {}
for c in CIRCS:
    for t, key in (("qtest", "qtest"), ("Muskit", "muskit")):
        e, l = ST.get((key, c, "exact")), ST.get((key, c, "loose"))
        if e is None:                      # Muskit was not run on Shor (see X.1)
            assert (t, c) == ("Muskit", "shor") and l is None
            STR[(c, t)] = None
            continue
        assert all(e[k] == l[k] for k in ("generated", "invalid", "filtered", "executed"))
        STR[(c, t)] = dict(gen=e["generated"], inv=e["invalid"], filt=e["filtered"], exe=e["executed"], strong=e["killed"],
                           weak=l["killed"], t=x3t("structural", t, c))
    q = qmutpy("structural", c)
    STR[(c, "QMutPy")] = q
    assert q["strong"] == q["weak"] == q["exe"], c          # every executed QMutPy mutant killed by both structural oracles
# totals must equal the structural table of results_all_tests.pdf (Muskit: 8 circuits)
tots = lambda tool, key: sum(STR[(c, tool)][key] for c in CIRCS if STR[(c, tool)])
assert [tots("qtest", k) for k in ("gen", "filt", "exe", "strong")] == [2044, 39, 2005, 2005]
assert tots("qtest", "exe") - tots("qtest", "weak") == 37
assert [tots("QMutPy", k) for k in ("gen", "inv", "exe", "strong", "weak")] == [1209, 243, 966, 966, 966]
assert all(STR[(c, "Muskit")]["strong"] == STR[(c, "Muskit")]["weak"] == STR[(c, "Muskit")]["exe"] for c in CIRCS if STR[(c, "Muskit")])
loose_surv = {c: STR[(c, "qtest")]["exe"] - STR[(c, "qtest")]["weak"] for c in CIRCS}
# the three examples quoted in the text are loose-oracle survivors (gate 1 of Bell is cx(0, 1); gate 0 of VQC is ry(0.5, 0))
_ls = lambda c: open(os.path.join(R, "partA_structural", "qtest", "%s_structural_loose.txt" % c), encoding="utf-8", errors="replace").read()
assert "- qubit_swap at gate 1\n" in _ls("bell")
assert "- param_negation at gate 0\n" in _ls("vqc") and "- param_perturbation at gate 0\n" in _ls("vqc")

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
NOTE = "Tools generate different mutants, so scores are shown per tool and are not a ranking."
X = range(len(CIRCS))
W3 = 0.27
OFF = {"qtest": -W3, "Muskit": 0.0, "QMutPy": W3}
LBL = [NAME[c] for c in CIRCS]



def fig_quantity(fname):
    """Mutants generated per circuit and tool (the same for the three kinds of test case), split into valid and invalid."""
    for c in CIRCS:                      # generated and invalid do not depend on the kind of test case
        for t in TOOLS:
            ds = [D[(c, t)] for D in (BEH, OPR, STR) if D[(c, t)] is not None]
            assert len({(d["gen"], d["inv"]) for d in ds}) == 1, (c, t)
    fig, ax = plt.subplots(figsize=(7.4, 2.4))          # same size, colours, circuit order and fonts as Figures X.2b and X.2c
    for t in TOOLS:
        for i, c in enumerate(CIRCS):
            d = BEH[(c, t)]
            x = i + OFF[t]
            ok = d["gen"] - d["inv"]
            ax.bar(x, ok, width=W3, color=TC[t])
            ax.bar(x, d["inv"], bottom=ok, width=W3, color="#c0504d")
            ax.text(x, d["gen"] + 12, "%d" % d["gen"], ha="center", fontsize=6)
    ax.set_ylabel("mutants generated"); ax.set_ylim(0, 850)
    ax.set_xticks(list(X)); ax.set_xticklabels(LBL, fontsize=7.5)
    ax.legend(handles=[Patch(color=TC[t], label=t) for t in TOOLS] + [Patch(color="#c0504d", label="invalid")],
              ncol=4, fontsize=7.5, frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, fname), dpi=200); plt.close(fig)


def fig_scores(D, names, title, fname):
    """Same layout for every kind of test case: score with the strong (exact) oracle, then with the weak (loose) oracle."""
    fig, (a2, a3) = plt.subplots(2, 1, figsize=(7.4, 4.8), sharex=True)
    for t in TOOLS:
        xs = [i + OFF[t] for i in X]
        for i, c in enumerate(CIRCS):
            d = D[(c, t)]
            if d is None:
                for ax in (a2, a3):
                    ax.text(xs[i], 3, "not run", rotation=90, ha="center", va="bottom", fontsize=6, color=TC[t])
                continue
            for ax, k in ((a2, "strong"), (a3, "weak")):
                v = pct(d[k], d["exe"])
                ax.bar(xs[i], v, width=W3, color=TC[t], label=t if (i == 0 and ax is a2) else None)
                ax.text(xs[i], v + 1.5, "%.0f" % v, ha="center", fontsize=6)
    for ax, n in ((a2, names[0]), (a3, names[1])):
        ax.set_ylabel("score (%)"); ax.set_ylim(0, 115)
        ax.set_title("Share of the run mutants killed, %s, %s oracle" % (title, n), loc="left", fontsize=9, fontweight="bold")
    a2.legend(ncol=3, fontsize=7.5, frameon=False, loc="lower right", bbox_to_anchor=(1.0, 1.08))
    a3.set_xticks(list(X)); a3.set_xticklabels(LBL, fontsize=7.5)
    fig.text(0.01, 0.005, NOTE, fontsize=6.5, color="#666")
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(os.path.join(FIG, fname), dpi=200); plt.close(fig)


def fig_time(D, fname):
    fig, ax = plt.subplots(figsize=(7.4, 2.4))
    for t in TOOLS:
        for i, c in enumerate(CIRCS):
            x = i + OFF[t]
            if D[(c, t)] is None:
                ax.text(x, 0.9, "not run", rotation=90, ha="center", va="bottom", fontsize=6, color=TC[t])
                continue
            v = D[(c, t)]["t"]
            ax.bar(x, v, width=W3, color=TC[t], label=t if i == 0 else None)
            ax.text(x, v * 1.08, ("%.0f" if v >= 100 else "%.1f") % v, ha="center", fontsize=6)
    ax.set_yscale("log"); ax.set_yticks([1, 2, 5, 10, 20, 50, 100, 200]); ax.set_yticklabels(["1", "2", "5", "10", "20", "50", "100", "200"])
    ax.set_ylim(0.8, 400); ax.set_ylabel("seconds (log scale)")
    ax.set_xticks(list(X)); ax.set_xticklabels(LBL, fontsize=7.5)
    ax.legend(ncol=3, fontsize=7.5, frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, fname), dpi=200); plt.close(fig)


for D, names, title, k in ((BEH, ORACLES, "behavioural test", "beh"), (OPR, ORACLES, "operator test", "op"),
                           (STR, ("exact", "loose"), "structural test", "str")):
    fig_scores(D, names, title, "x2_%s_scores.png" % k)
fig_quantity("x2_quantity.png")

blind = [c for c in CIRCS if all(BEH[(c, t)]["weak"] == 0 for t in TOOLS)]
assert blind == ["qrng", "qft", "vqc"]       # after the DJ weak-test fix (DJ now kills: see bench/common.py and README.md, "Deutsch-Jozsa, weak oracle: refreshed references")
CANT = blind          # no single-gate mutant can fail these weak tests
assert all(BEH[(c, "qtest")]["strong"] == BEH[(c, "qtest")]["exe"] for c in CIRCS)
WO = {t: (sum(BEH[(c, t)]["weak"] for c in CIRCS if c not in CANT), sum(BEH[(c, t)]["exe"] for c in CIRCS if c not in CANT)) for t in TOOLS}
assert WO == {"qtest": (440, 988), "Muskit": (314, 1223), "QMutPy": (224, 620)}, WO
# the weak behavioural assertions of these four circuits, quoted from bench/common.py
import inspect
from bench import common
WEAK_SRC = inspect.getsource(common._weak)
WEAK_ASSERT = {"qrng": 'probs.get("000", 0) < 1.0',
               "qft": "Operator(qc).is_unitary()", "vqc": "len(probs) > 1"}
for a in WEAK_ASSERT.values():
    assert ("assert " + a) in WEAK_SRC, a

# Where QMutPy scores above qtest (weak oracles only) and why. by_category.json: by_category.py, kills per kind of mutation
BC = json.load(open(os.path.join(HERE, "by_category.json")))
BC.update(json.load(open(op_update.BYCAT_NEW)))      # qtest operator rows after drop_equivalent (the other rows are unchanged)
bc = lambda c, su, t, k: BC["%s|%s|%s|%s" % (c, su, t, k)]
for c in CIRCS:                         # the split adds up to Tables X.2a and X.2b
    for su, D in (("beh", BEH), ("op", OPR)):
        for t in TOOLS:
            assert [bc(c, su, t, "I")[j] + bc(c, su, t, "DR")[j] for j in (0, 1)] == [D[(c, t)]["exe"], D[(c, t)]["weak"]], (c, su, t)
above = {su: [c for c in CIRCS if pct(D[(c, "QMutPy")]["weak"], D[(c, "QMutPy")]["exe"]) > pct(D[(c, "qtest")]["weak"], D[(c, "qtest")]["exe"])]
         for su, D in (("beh", BEH), ("op", OPR))}
assert above == {"beh": ["shor"], "op": ["qrng", "dj", "qft", "param", "shor", "vqc"]}, above
for D in (BEH, OPR, STR):               # strong / exact oracle: qtest never below QMutPy
    assert all(pct(D[(c, "qtest")]["strong"], D[(c, "qtest")]["exe"]) >= pct(D[(c, "QMutPy")]["strong"], D[(c, "QMutPy")]["exe"]) for c in CIRCS)
import importlib
from qiskit.quantum_info import Statevector
from qtest.mutants import generate_all_mutants
from qtest.mutant_filter import filter_mutants
# Operator test, weak oracle: qtest's mutants by inserted gate (op_by_gate.py), grouped by what the gate does to the matrix
OBG = json.load(open(op_update.OBG_NEW))                       # qtest operator test after drop_equivalent
OBGS = json.load(open(os.path.join(HERE, "op_by_gate.json")))   # duplicates only: the executed mutants of the structural test
for c in CIRCS:
    assert sum(v[0] for v in OBG[c].values()) == OPR[(c, "qtest")]["exe"] and sum(v[1] for v in OBG[c].values()) == OPR[(c, "qtest")]["weak"], c
    assert sum(v[0] for k, v in OBG[c].items() if k.startswith("ins_")) == bc(c, "op", "qtest", "I")[0], c
GROUPS = [("phase", ["ins_z", "ins_s", "ins_cz"]), ("move", ["ins_x", "ins_y", "ins_cx"]), ("size", ["ins_h"])]
assert all(k in sum((g for _, g in GROUPS), []) for c in CIRCS for k in OBG[c] if k.startswith("ins_"))
gsum = lambda gates, circs=CIRCS: [sum(OBG[c].get(g, [0, 0])[j] for c in circs for g in gates) for j in (0, 1)]
FLAT = ["qrng", "qft", "param"]          # every entry of the matrix has the same size
_phase_seen = [c for c in CIRCS if gsum(GROUPS[0][1], [c])[1] > 0]
assert _phase_seen == ["dj", "grover", "shor"], _phase_seen
assert gsum(GROUPS[1][1], FLAT)[1] == 0
LOWER = [c for c in above["op"] if c not in ("dj", "param")]       # dj: a tie; param: a few mutants apart
assert [c for c in above["op"] if c not in LOWER] == ["dj", "param"]
ins_share_q = [pct(bc(c, "op", "qtest", "I")[0], OPR[(c, "qtest")]["exe"]) for c in LOWER]
ins_share_m = [pct(bc(c, "op", "QMutPy", "I")[0], OPR[(c, "QMutPy")]["exe"]) for c in above["op"]]
# Shor, behavioural test, weak oracle: QMutPy's insertions by source line
_qs = open(os.path.join(Q37, "shor_strong.txt"), encoding="utf-8", errors="replace").read()
_line = {}
for blk in re.split(r"\n\s+- \[#", _qs)[1:]:
    pl = [l for l in blk.splitlines() if l.startswith("+") and "__qmutpy_qgi_func__" in l]
    if pl:
        _line[blk.split("]")[0].strip()] = pl[0].split("__qmutpy_qgi_func__")[1].strip()
shor_qgi = [r for r in QP["behavioural"] if r["circuit"] == "shor" and r["op"] == "QGI"]
shor_by_line = {}
for r in shor_qgi:
    d = shor_by_line.setdefault(_line[r["mutant"]], [0, 0]); d[0] += 1; d[1] += r["weak"] == "killed"
assert shor_by_line == {"(qc, range(n_count))": [14, 14], "(qc, n_count)": [11, 0]}, shor_by_line
assert bc("shor", "beh", "QMutPy", "I") == [25, 14]
# Shor, behavioural test, weak oracle: qtest's insertions by register (shor_registers.py)
SREG = json.load(open(os.path.join(HERE, "shor_registers.json")))
# Parameterized (h then rz(pi/2), 1 qubit), operator test, weak oracle: mutants that change the h, change the rz, or insert a gate
_pq = importlib.import_module("bench.circuits_src.param").build()
assert [i.operation.name for i in _pq.data] == ["h", "rz"]
PAR = {t: {k: [0, 0] for k in ("h", "rz", "ins")} for t in ("qtest", "QMutPy")}
for m in filter_mutants(_pq, generate_all_mutants(_pq, False), Statevector(_pq), only_duplicates=True, drop_equivalent=True).kept:
    k = "ins" if m.operator == "gate_insertion" else ("rz" if m.circuit.data and m.circuit.data[0].operation.name == "h" else "h")
    PAR["qtest"][k][0] += 1
    try:
        common.check_operator("param", "weak", m.circuit)
    except AssertionError:
        PAR["qtest"][k][1] += 1
_pt = open(os.path.join(Q37, "operator", "param_operator_strong.txt"), encoding="utf-8", errors="replace").read()
_pdiff = {blk.split("]")[0].strip(): blk for blk in re.split(r"\n\s+- \[#", _pt)[1:]}
for r in QP["operator"]:
    if r["circuit"] != "param" or r["strong"] not in ("killed", "survived"):
        continue
    if r["op"] in ("QGI", "QMI"):
        k = "ins"
    else:
        k = "h" if re.search(r"^-\s*6:\s*qc\.h\(0\)", _pdiff[r["mutant"]], re.M) else "rz"
        assert k == "h" or re.search(r"^-\s*7:\s*qc\.rz\(", _pdiff[r["mutant"]], re.M)
    PAR["QMutPy"][k][0] += 1; PAR["QMutPy"][k][1] += r["weak"] == "killed"
for t in ("qtest", "QMutPy"):
    assert [sum(v[j] for v in PAR[t].values()) for j in (0, 1)] == [OPR[("param", t)]["exe"], OPR[("param", t)]["weak"]], (t, PAR[t])
assert [SREG["counting"][j] + SREG["work"][j] for j in (0, 1)] == bc("shor", "beh", "qtest", "I") and SREG["work"][1] == 0
# the four weak assertions that kill nothing: the concrete facts quoted in the text
from qiskit import QuantumCircuit
_m = QuantumCircuit(3); _m.h(0); _m.h(1)                       # QRNG with h(2) deleted
assert abs(Statevector(_m).probabilities_dict()["000"] - 0.25) < 1e-12
common.check("qrng", "weak", _m)                              # passes
# Deutsch-Jozsa: rounding residues (about 1e-37) count as outputs, so the assertion never fails
_dj = importlib.import_module("bench.circuits_src.dj").build()
_dm = _dj.copy(); assert _dm.data[0].operation.name == "x"; _dm.data.pop(0)            # x(2) deleted
_pd = Statevector(_dm).probabilities_dict()
assert all(k[1:] == "00" for k, v in _pd.items() if v > 1e-9) and any(k[1:] != "00" and v < 1e-30 for k, v in _pd.items())
try:
    common.check("dj", "weak", _dm); raise SystemExit("fixed DJ weak test should fail on x(2) deleted")
except AssertionError:
    pass                                                      # the fixed test (outputs above 1e-9 only) kills it
dj_clean = 0
for m in filter_mutants(_dj, generate_all_mutants(_dj, False), Statevector(_dj), only_duplicates=False).kept:
    dj_clean += not [k for k, v in Statevector(m.circuit).probabilities_dict().items() if v > 1e-9 and k[1:] != "00"]
assert BEH[("dj", "qtest")]["weak"] == dj_clean == 47 and BEH[("dj", "qtest")]["exe"] == 162   # corrected test = the 1e-9 count

H = []
W = H.append


def f1(x):
    return "%.1f%%" % x


def table(D, filt_label, names=ORACLES):
    W("<table class='small'><tr><th>circuit</th><th>tool</th><th>generated</th><th>invalid</th><th>%s</th><th>executed</th>"
      "<th>killed, %s oracle</th><th>score, %s oracle</th><th>killed, %s oracle</th><th>score, %s oracle</th>"
      "<th>time (s)</th></tr>" % ((filt_label,) + (names[0],) * 2 + (names[1],) * 2))
    for c in CIRCS:
        for i, t in enumerate(TOOLS):
            d = D[(c, t)]
            first = '<td rowspan="3"><b>%s</b> (%d%s)</td>' % (NAME[c], QUBITS[c], " qubits" if c == "bell" else "") if i == 0 else ""
            if d is None:
                W("<tr>%s<td>%s</td><td colspan='9'>not run (see X.1)</td></tr>" % (first, t))
                continue
            inv = "%d" % d["inv"]
            if t == "QMutPy" and d["crash"]:
                inv = "%d (%d + %d crash)" % (d["inv"], d["inc"], d["crash"])
            W("<tr class='%s'>%s<td>%s</td><td>%d</td><td>%s</td><td>%d</td><td>%d</td><td>%d</td><td>%s</td><td>%d</td><td>%s</td><td>%.1f</td></tr>" % (
                "top" if i == 0 else "", first, t, d["gen"], inv, d["filt"], d["exe"], d["strong"], f1(pct(d["strong"], d["exe"])),
                d["weak"], f1(pct(d["weak"], d["exe"])), d["t"]))
    W("</table>")


def time_note(kind):
    lo, hi = fixed_range(kind)
    return ("Time: %s oracle, median of the 6 runs of X.3, including a fixed cost of %.1f&ndash;%.1f s per run."
            % (FIRST[kind], lo, hi))
W("<h2>X.2 Results per circuit</h2>")
W('<p class="q"><b>Question.</b> Do the totals in X.1 hold on every circuit, or do they hide large differences between circuits?</p>')

W('<figure><img class="full" src="figures/x2_quantity.png"><figcaption>Figure X.2a: mutants generated per circuit and tool, the same for '
  'the three test types. Invalid: never received a verdict (defined in X.1). How many valid mutants are then run '
  'depends on the test type (qtest&#39;s filter), see Tables X.2a to X.2c.</figcaption></figure>')
W('<h3>Behavioural tests</h3>')
W('<p>Table X.2a. One row per circuit and tool. Qubit counts in brackets. Score = killed / executed. qtest&#39;s strong score is 100%% on every circuit by construction (X.1).</p>' % ())
table(BEH, "filtered")
W('<p class="note">%s</p>' % time_note("behavioural"))
W('<figure><img src="figures/x2_beh_scores.png"><figcaption>Figure X.2b: behavioural tests, per circuit and tool: '
  'share of the run mutants killed by the strong oracle (top) and by the weak oracle (bottom).</figcaption></figure>')

W('<h3 class="pb">Operator tests</h3>')
W('<p>Table X.2b. Muskit runs the same mutants as in Table X.2a. QMutPy generates the same number of mutants, but the '
  'gate it inserts can change between runs (Setup). qtest removes duplicates and equivalent mutants before an operator test, '
  'so it runs more mutants here than in Table X.2a (QRNG: %d instead of %d). '
  '<b>Strong oracle</b>: the full matrix equals the expected one (up to global phase). '
  '<b>Weak oracle</b>: the size of every matrix entry equals the expected one (signs and phases ignored).</p>'
  % (OPR[("qrng", "qtest")]["exe"], BEH[("qrng", "qtest")]["exe"]))
table(OPR, "filtered")
W('<p class="note">%s</p>' % time_note("operator"))
W('<figure><img src="figures/x2_op_scores.png"><figcaption>Figure X.2d: operator tests, per circuit and tool: '
  'share of the run mutants killed by the strong oracle (top) and by the weak oracle (bottom).</figcaption></figure>')

W('<h3 class="pb">Structural tests</h3>')
W('<p>Table X.2c. Same mutants as in Table X.2b for qtest and Muskit; QMutPy&#39;s inserted gates can change again. '
  '<b>Exact oracle</b>: the full gate list equals the expected one. '
  '<b>Loose oracle</b>: qubit count, gate counts and depth equal the expected ones.</p>')
table(STR, "filtered (duplicates only)", ("exact", "loose"))
W('<p class="note">%s Muskit not run on Shor (X.1).</p>' % time_note("structural"))
W('<figure><img src="figures/x2_str_scores.png"><figcaption>Figure X.2f: structural tests, per circuit and tool: '
  'share of the run mutants killed by the exact oracle (top) and by the loose oracle (bottom).</figcaption></figure>')

W("<h3 class=\"pb\">What the per-circuit view shows</h3><ol>")
WHY0 = {"qrng": "fails only if the circuit always outputs 000, i.e. all three <code>h</code> removed. One change cannot do "
                 "that: with <code>h(2)</code> deleted, P(000) = 1/4, and the assertion passes.",
        "qft": "every circuit without measurement is unitary, mutants included: it cannot fail.",
        "vqc": "fails only if the circuit has one single output; one changed gate never produces that."}
KEPT = ("<p>These three oracles are kept because they show that mutation testing exposes a test that cannot fail. Without them, the weak "
        "behavioural totals are: qtest %d of %d (%.1f%%), Muskit %d of %d (%.1f%%), QMutPy %d of %d (%.1f%%).</p>"
        % tuple(x for t in TOOLS for x in (WO[t][0], WO[t][1], pct(*WO[t]))))
W("<li><b>On QRNG, QFT and VQC, no single-gate mutant can fail the weak behavioural oracle</b> (Table X.2a):"
  "<table class='code'>"
  + "".join("<tr><td>%s</td><td><code>assert %s</code></td><td>%s</td></tr>" % (NAME[c], htmlesc(WEAK_ASSERT[c]), WHY0[c]) for c in CANT) +
  "</table>"
  + KEPT + "</li>")
f0 = lambda n, d: "%.0f%%" % pct(n, d)
_g = lambda i: gsum(GROUPS[i][1])
W("<li><b>Operator test, weak oracle: why qtest scores below QMutPy on %s</b><ul>" % ", ".join(NAME[c] for c in LOWER))
W("<li>X.1 showed that the weak oracle misses mutants that the strong oracle kills. Here are the gates it misses, and why that "
  "costs qtest more than QMutPy on these four circuits. qtest&#39;s inserted gates, all circuits:"
  "<table class='keep'><tr><th>inserted gate</th><th>what it does to the matrix</th><th>killed by the weak oracle</th></tr>"
  "<tr><td><code>z</code>, <code>s</code>, <code>cz</code></td><td>changes a sign or phase, not a size</td><td>%d of %d</td></tr>"
  "<tr><td><code>x</code>, <code>y</code>, <code>cx</code></td><td>moves entries</td><td>%d of %d</td></tr>"
  "<tr><td><code>h</code></td><td>changes sizes</td><td>%d of %d</td></tr></table>"
  "<code>z</code>, <code>s</code>, <code>cz</code> are the sign and phase blind spot of X.1: seen only when a later <code>h</code> "
  "turns the phase into a size (%s). <code>x</code>, <code>y</code>, <code>cx</code> are a second blind spot: they move entries "
  "without changing their sizes, so when every entry has the same size (%s) the size matrix does not change at all (0 of %d).</li>"
  % (_g(0)[1], _g(0)[0], _g(1)[1], _g(1)[0], _g(2)[1], _g(2)[0], ", ".join(NAME[c] for c in _phase_seen),
     ", ".join(NAME[c] for c in FLAT), gsum(GROUPS[1][1], FLAT)[0]))
W("<li>qtest inserts every gate at every position: insertions are %.0f&ndash;%.0f%% of its mutants on these four circuits, "
  "against %.0f%% for QMutPy.</li>" % (min(ins_share_q), max(ins_share_q), min(ins_share_m)))
assert max(ins_share_m) - min(ins_share_m) < 1
W("<li>The strong oracle kills these mutants: qtest scores %.0f&ndash;100%% with it on these four circuits.</li></ul></li>"
  % min(pct(OPR[(c, "qtest")]["strong"], OPR[(c, "qtest")]["exe"]) for c in LOWER))
W("<li><b>Operator test, weak oracle, Parameterized: qtest kills %d of %d, QMutPy %d of %d</b><ul>"
  % (OPR[("param", "qtest")]["weak"], OPR[("param", "qtest")]["exe"], OPR[("param", "QMutPy")]["weak"], OPR[("param", "QMutPy")]["exe"]))
W("<li>Circuit: <code>h(0); rz(&pi;/2, 0)</code>. Every matrix entry has size 1/&radic;2, set by the <code>h</code>. "
  "The weak oracle sees almost only mutants that change the <code>h</code>:"
  "<table class='keep'><tr><th>mutants that</th><th>qtest: killed of run</th><th>QMutPy: killed of run</th></tr>%s</table></li>"
  % "".join("<tr><td>%s</td><td>%d of %d</td><td>%d of %d</td></tr>" % (lab, PAR["qtest"][k][1], PAR["qtest"][k][0], PAR["QMutPy"][k][1], PAR["QMutPy"][k][0])
            for k, lab in (("h", "replace or delete the <code>h</code>"), ("rz", "replace, delete or change the angle of the <code>rz</code>"), ("ins", "insert a gate"))))
assert PAR["QMutPy"]["h"][0] - PAR["qtest"]["h"][0] == 2
# QMutPy's deletion of the h (QGD) and its replacements of the h by i and id (QGR) give the same matrix; all three killed
from qiskit.quantum_info import Operator
_rz = QuantumCircuit(1); _rz.rz(1.5707963267948966, 0)
_c = QuantumCircuit(1); _c.id(0); _c.rz(1.5707963267948966, 0)      # i and id are the same identity gate
assert Operator(_c) == Operator(_rz)
_dup = [r for r in QP["operator"] if r["circuit"] == "param" and r["op"] in ("QGD", "QGR")
        and re.search(r"^-\s*6:\s*qc\.h\(0\)", _pdiff[r["mutant"]], re.M)
        and re.search(r"^\+\s*6:\s*(pass|qc\.i\(0\)|qc\.id\(0\))\s*$", _pdiff[r["mutant"]], re.M)]
assert len(_dup) == 3 and all(r["weak"] == "killed" for r in _dup)
assert OPR[("param", "QMutPy")]["weak"] - 2 - OPR[("param", "qtest")]["weak"] == 1
_pk, _pe = OPR[("param", "QMutPy")]["weak"] - 2, OPR[("param", "QMutPy")]["exe"] - 2
# the remaining mutant: a rotation inserted at the end of the circuit. qtest's end insertions (x, y, z, h, s) all survive;
# QMutPy's rx(pi/2) after the rz and Muskit's sx at the end are killed by the weak operator oracle
_end = []
for m in filter_mutants(_pq, generate_all_mutants(_pq, False), Statevector(_pq), only_duplicates=True, drop_equivalent=True).kept:
    if m.operator == "gate_insertion" and [i.operation.name for i in m.circuit.data[:2]] == ["h", "rz"]:
        try:
            common.check_operator("param", "weak", m.circuit); _end.append((m.circuit.data[2].operation.name, "survived"))
        except AssertionError:
            _end.append((m.circuit.data[2].operation.name, "killed"))
        try:
            common.check_operator("param", "strong", m.circuit); raise RuntimeError("strong oracle misses an end insertion")
        except AssertionError:
            pass
assert sorted(g for g, _ in _end) == ["h", "s", "x", "y", "z"] and all(v == "survived" for _, v in _end), _end
_rx = [r for r in QP["operator"] if r["circuit"] == "param" and r["op"] == "QGI" and "circ.rx(arg1, arg2)" in _pdiff[r["mutant"]]]
assert len(_rx) == 1 and _rx[0]["weak"] == "killed"
_msx = [r for r in mko if r["circuit"] == "param" and r["file"] == "50AddGate_sx_inGap_3_.py"]
assert len(_msx) == 1 and _msx[0]["weak"] == "killed"
W("<li>Duplicates: QMutPy deletes the <code>h</code> three times (<code>pass</code>, <code>i(0)</code>, <code>id(0)</code>), "
  "same matrix, all killed. Counted once: %d of %d against %d of %d for qtest.</li>"
  % (_pk, _pe, OPR[("param", "qtest")]["weak"], OPR[("param", "qtest")]["exe"]))
# place-by-place comparison of the three tools' insertions (insertion_study/step4_summary.json, step4_compare.py)
IST = json.load(open(os.path.join(HERE, "insertion_study", "step4_summary.json")))
n_places = IST["places"]
_only = {o: (d["muskit_only"], d["qmutpy_only"]) for o, d in IST["oracles"].items()}
assert _only == {"beh_strong": ([], []), "beh_weak": ([], []), "op_strong": ([], []),
                 "op_weak": ([["param", 2, ["sx on q[0]"]]], [["param", 2, ["rx(1.571,) on q[0]"]]])}, _only
W("<li>The one extra kill: QMutPy&#39;s <code>rx(&pi;/2)</code> at the end of the circuit is killed; qtest&#39;s 5 insertions "
  "there (<code>x</code>, <code>y</code>, <code>z</code>, <code>h</code>, <code>s</code>) all survive, because qtest inserts "
  "no rotation gate. A place-by-place comparison of the three tools&#39; insertions (9 circuits, %d places, 4 oracles) "
  "finds this limit only here, with the weak operator oracle: QMutPy&#39;s <code>rx</code> and Muskit&#39;s <code>sx</code>. "
  "The strong oracle kills qtest&#39;s 5 insertions.</li></ul></li>" % n_places)
# QFT, operator test, weak oracle: Muskit above qtest. qtest's deletions/replacements by the gate they change
_qq = importlib.import_module("bench.circuits_src.qft").build()
_qo = [i.operation.name for i in _qq.data]
QFTCH = {g: [0, 0] for g in ("h", "cp", "swap")}
for m in filter_mutants(_qq, generate_all_mutants(_qq, False), Statevector(_qq), only_duplicates=True, drop_equivalent=True).kept:
    if m.operator not in ("replacement", "deletion"):
        continue
    _n = [i.operation.name for i in m.circuit.data]
    j = next((i for i in range(len(_qo)) if i >= len(_n) or _n[i] != _qo[i]), None)
    if m.operator == "deletion" and j is None:
        j = len(_qo) - 1
    QFTCH[_qo[j]][0] += 1
    try:
        common.check_operator("qft", "weak", m.circuit)
    except AssertionError:
        QFTCH[_qo[j]][1] += 1
assert sum(v[0] for v in QFTCH.values()) == OBG["qft"]["replacement"][0] + OBG["qft"]["deletion"][0]
assert sum(v[1] for v in QFTCH.values()) == OBG["qft"]["replacement"][1] + OBG["qft"]["deletion"][1]
# Muskit: its gate list has no cp; its deletion/replacement files of QFT lose the cp lines before the mutated gate
import glob
_mq = os.path.join(HERE, "muskit_qft_mutants")
_src = [l.strip() for l in open(os.path.join(ROOT, "bench", "muskit_src", "qft.py")) if l.strip().startswith("qc.")]
_mv = {r["file"]: r for r in mko if r["circuit"] == "qft"}
_broken, _ok, _targets = [0, 0], [0, 0], Counter()
for f in sorted(glob.glob(os.path.join(_mq, "*Mutations", "*.py"))):
    ml = [l.strip() for l in open(f) if l.strip().startswith("qc.")]
    lost_cp = sum(1 for l in _src if l.startswith("qc.cp(") and l not in ml)
    lost_other = [l for l in _src if not l.startswith("qc.cp(") and l not in ml]
    assert len(lost_other) == 1, f                        # exactly one h or swap deleted or replaced
    _targets[lost_other[0].split("(")[0]] += 1
    r = _mv[os.path.basename(f)]
    d = _broken if lost_cp else _ok
    d[0] += 1; d[1] += r["weak"] == "killed"
assert set(_targets) <= {"qc.h", "qc.swap"} and _broken[0] + _ok[0] == len([r for r in mko if r["circuit"] == "qft" and r["cat"] != "Add" and r["weak"] != "error"])
W("<li><b>Operator test, weak oracle, QFT: qtest %s, Muskit %s</b><ul>"
  % (f0(OPR[("qft", "qtest")]["weak"], OPR[("qft", "qtest")]["exe"]), f0(OPR[("qft", "Muskit")]["weak"], OPR[("qft", "Muskit")]["exe"])))
_cs = [QFTCH["cp"][j] + QFTCH["swap"][j] for j in (0, 1)]
W("<li>The weak oracle rarely sees a change of a <code>cp</code> or <code>swap</code> gate: qtest deletes or replaces them "
  "%d times, %d killed. Muskit has no <code>cp</code> in its gate list, so it never changes one.</li>" % (_cs[0], _cs[1]))
W("<li>Muskit bug: in %d of its %d deletions and replacements on QFT, it also silently drops the <code>cp</code> gates.</li></ul></li>"
  % (_broken[0], _broken[0] + _ok[0]))
W("<li><b>Behavioural test, weak oracle, Shor: qtest %s, QMutPy %s</b><ul>"
  % (f0(BEH[("shor", "qtest")]["weak"], BEH[("shor", "qtest")]["exe"]), f0(BEH[("shor", "QMutPy")]["weak"], BEH[("shor", "QMutPy")]["exe"])))
assert "peak > 0.8" in open(os.path.join(ROOT, "bench", "common.py"), encoding="utf-8").read()
assert [SREG["counting01"][j] + SREG["counting23"][j] for j in (0, 1)] == SREG["counting"]
_sq, _sm = BEH[("shor", "qtest")], BEH[("shor", "QMutPy")]
assert _sq["strong"] == _sq["exe"]
_wq, _wm = SREG["work"][0], shor_by_line["(qc, n_count)"][0]
W("<li>The weak oracle checks that the counting qubits (0&ndash;3) give 0, 4, 8 or 12 with probability above 0.8; it never "
  "reads the work qubits (4&ndash;7). Insertions only:</li>")
W("<li>qtest inserts one gate at a time, on any of the 8 qubits: work qubits %d of %d killed, counting qubits 0&ndash;1 %d of %d, "
  "counting qubits 2&ndash;3 %d of %d.</li>"
  % (SREG["work"][1], SREG["work"][0], SREG["counting01"][1], SREG["counting01"][0], SREG["counting23"][1], SREG["counting23"][0]))
W("<li>QMutPy inserts at only 2 places in the circuit script: after <code>qc.h(range(n_count))</code>, one gate on all 4 counting "
  "qubits at once (including qubits 2&ndash;3), %d of %d killed; after <code>qc.x(n_count)</code> (work qubit 4), %d of %d.</li>"
  % (shor_by_line["(qc, range(n_count))"][1], shor_by_line["(qc, range(n_count))"][0],
     shor_by_line["(qc, n_count)"][1], shor_by_line["(qc, n_count)"][0]))
W("<li>Insertions on work qubits are %d of qtest&#39;s %d executed mutants (%.0f%%) against %d of QMutPy&#39;s %d (%.0f%%), and none "
  "are killed.</li>" % (_wq, _sq["exe"], pct(_wq, _sq["exe"]), _wm, _sm["exe"], pct(_wm, _sm["exe"])))
W("<li>The split between counting qubits 0&ndash;1 and 2&ndash;3 is observed; we did not derive it from the test.</li>")
W("<li>The strong oracle kills all %d of qtest&#39;s executed mutants.</li></ul></li>" % _sq["exe"])
# Structural test, loose oracle: qtest's survivors by operator (counts.jsonl, repetition 1) against its executed mutants
_ls_ops = Counter()
for c in CIRCS:
    _ls_ops.update(ST[("qtest", c, "loose")].get("survivor_operators") or {})
_ls_exe = Counter()
for c in CIRCS:
    for k, v in OBGS[c].items():
        _ls_exe[k] += v[0]                 # same executed mutants as the structural test (duplicates removed)
KEEP3 = ["qubit_swap", "param_negation", "param_perturbation"]
assert set(_ls_ops) == set(KEEP3) and all(_ls_ops[k] == _ls_exe[k] for k in KEEP3) and sum(_ls_ops.values()) == sum(loose_surv.values())
below = [c for c in CIRCS if loose_surv[c] > 0]
assert all(STR[(c, t)] is None or STR[(c, t)]["weak"] == STR[(c, t)]["exe"] for c in CIRCS for t in ("Muskit", "QMutPy"))
W("</ol>")

CSS = """
@page { size: A4 portrait; margin: 13mm 13mm; }
body { font-family: 'Segoe UI', Arial, sans-serif; color: #222; font-size: 10pt; }
h2 { font-size: 14pt; margin: 0 0 6px; }
h3 { font-size: 11pt; margin: 10px 0 4px; }
.pb { break-before: page; }
table { border-collapse: collapse; width: 100%; margin: 6px 0 2px; font-size: 8.8pt; }
table.small { font-size: 8pt; }
tr { break-inside: avoid; }
tr.top td { border-top: 2px solid #666; }
th { background: #eee; text-align: left; padding: 3px 5px; border: 1px solid #999; }
td { padding: 2px 5px; border: 1px solid #999; vertical-align: top; }
.note { font-size: 8.2pt; color: #444; margin: 2px 0 8px; }
table.keep { width: auto; break-inside: avoid; font-size: 8.5pt; } table.keep td, table.keep th { text-align: center; }
table.code { width: 100%; margin: 3px 0; } table.code td { border: none; border-bottom: 1px solid #eee; padding: 2px 8px 2px 0; } table.code td:nth-child(2) { white-space: nowrap; }
ul { margin: 2px 0 4px 18px; padding: 0; }
.q { margin: 4px 0; }
ol { margin: 2px 0 4px 18px; padding: 0; } li { margin: 3px 0; }
figure { margin: 6px 0 10px; text-align: center; break-inside: avoid; }
figure img { max-width: 100%; } figure img.full { width: 100%; }
figcaption { font-size: 8.5pt; font-style: italic; color: #555; text-align: center; }
code { font-size: 8pt; background: #f3f3f3; padding: 0 2px; }
"""
html = '<!doctype html><html><head><meta charset="utf-8"><title>X.2 Results per circuit</title><style>%s</style></head><body>%s</body></html>' % (CSS, "\n".join(H))
hp = os.path.join(HERE, "x2_page.html")
open(hp, "w", encoding="utf-8").write(html)
pdf = os.path.join(HERE, "x2_page.pdf")
_before = os.path.getmtime(pdf) if os.path.exists(pdf) else 0
subprocess.run([r"C:\Program Files\Google\Chrome\Application\chrome.exe", "--headless", "--disable-gpu", "--no-pdf-header-footer",
                "--print-to-pdf=" + pdf, "file:///" + hp.replace("\\", "/").replace(" ", "%20")], check=True, timeout=120)
assert os.path.getmtime(pdf) > _before, "x2_page.pdf not rewritten: close it in the PDF viewer and run again"
for c in CIRCS:
    print(c, {t: (BEH[(c, t)]["strong"], BEH[(c, t)]["weak"], BEH[(c, t)]["exe"], round(BEH[(c, t)]["t"], 1)) for t in TOOLS})
print("wrote", pdf)
