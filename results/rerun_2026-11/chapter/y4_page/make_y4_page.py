"""Builds y4_page.pdf: section Y.4 (real faults, Bugs4Q: 6 ported pairs). Mutants are made from the FIXED circuit and judged by
the pair's developer test (tests/benchmarks/test_bugs4q_<pair>.py). Every number is read from saved files and checked:
  qtest   results/rerun_2026-11/partB/b4/<pair>.json, runs.jsonl; buggy_check.json (test on buggy version; qtest mutants equal to the bug)
  Muskit  results/rerun_2026-11/partB4_other/muskit/bugs4q_<pair>.rep{1,2,3}.judge.json / .gen.json, runs.jsonl, muskit_src/
  QMutPy  results/rerun_2026-12_qmutpy37/b4/bugs4q_<pair>.rep{1,2,3}.log, runs.jsonl (Python 3.7 env); kills_b4.csv (failure type)
  real bug: results/rerun_2026-12_y4/{muskit,qmutpy}.json (real_bug_check.py: same comparison as qtest's buggy_check)
Counting rules as Y.1; counts from run 1 (qtest and QMutPy identical in all runs; Muskit kills given as a range).
Run: python results/rerun_2026-11/chapter/y4_page/make_y4_page.py   (needs matplotlib and Chrome)"""
import csv, json, os, re, subprocess
from collections import Counter
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
R = os.path.join(ROOT, "results", "rerun_2026-11")
B4, B4O = os.path.join(R, "partB", "b4"), os.path.join(R, "partB4_other")
Q37 = os.path.join(ROOT, "results", "rerun_2026-12_qmutpy37")
RB = os.path.join(ROOT, "results", "rerun_2026-12_y4")
FIG = os.path.join(HERE, "figures")
os.makedirs(FIG, exist_ok=True)
TOOLS = ["qtest", "Muskit", "QMutPy"]
TC = {"qtest": "#2b6cb0", "Muskit": "#dd883d", "QMutPy": "#7a68b3"}
PAIRS = ["b08", "b23", "b24", "b25", "b40", "b43"]
jl = lambda p: [json.loads(l) for l in open(p)]

QR = {r["key"]: r for r in jl(os.path.join(B4, "runs.jsonl"))}
assert all(QR[p]["status"] == "finished" and QR[p]["rc"] == 0 for p in PAIRS)
CNT, SURVWHY = {}, {}
for p in PAIRS:
    d = json.load(open(os.path.join(B4, p + ".json")))
    assert len(d) == 1
    v = list(d.values())[0]
    assert v["total_generated"] == v["filtered_out"] + v["executed"] and v["executed"] == v["killed"] + len(v["survived"])
    CNT[("qtest", p)] = dict(gen=v["total_generated"], inv=0, filt=v["filtered_out"], exe=v["executed"], killed=v["killed"])
    SURVWHY[p] = Counter(s["reason"] for s in v["survived"])
BUG = json.load(open(os.path.join(B4, "buggy_check.json")))
assert all(BUG[p]["fixed_test"] == "pass" and BUG[p]["buggy_test"] == "fail" for p in PAIRS)     # the test catches every real bug
assert all(BUG[p]["mutants_of_fixed"] == CNT[("qtest", p)]["gen"] for p in PAIRS)

MR = {r["key"]: r for r in jl(os.path.join(B4O, "runs.jsonl"))}
assert MR["muskit|bugs4q_b08|1"]["gen_status"] == "timeout" and MR["muskit|bugs4q_b08|1"]["gen_seconds"] >= 900
MPAIRS = [p for p in PAIRS if p != "b08"]
MK = {}
for p in MPAIRS:
    reps = []
    for k in (1, 2, 3):
        assert MR["muskit|bugs4q_%s|%d" % (p, k)]["status"] == "finished"
        j = json.load(open(os.path.join(B4O, "muskit", "bugs4q_%s.rep%d.judge.json" % (p, k))))
        assert j["fatal"] is None and j["killed"] + j["survived"] == j["generated"]
        reps.append(dict(gen=j["generated"] + j["export_errors"], inv=j["export_errors"] + j["load_errors"], filt=0,
                         exe=j["generated"] - j["load_errors"], killed=j["killed"]))
        assert j["load_errors"] == 0
    assert len({(r["gen"], r["inv"]) for r in reps}) == 1
    CNT[("Muskit", p)] = reps[0]
    MK[p] = [r["killed"] for r in reps]
# why b08 has no Muskit result: its only gate, crz, is not in Muskit's gate list, so Muskit sees no gate
MUSKIT_GATES = ("x", "h", "p", "t", "s", "z", "y", "id", "rx", "ry", "rz", "sx", "swap", "rzz", "rxx", "cx", "cz", "ccx", "cswap")  # Muskit/QuantumGates.py AllGates
qg = os.path.join(ROOT, "envs", "muskit", "Lib", "site-packages", "Muskit", "QuantumGates.py")
assert 'AllGates = ("x", "h", "p", "t", "s", "z", "y", "id", "rx", "ry", "rz", "sx", "swap", "rzz", "rxx", "cx", "cz", "ccx", "cswap")' in open(qg).read()
GATES = {p: Counter(re.findall(r"^qc\.(\w+)\(", open(os.path.join(B4O, "muskit_src", "bugs4q_%s.py" % p)).read(), re.M)) for p in PAIRS}
UNK = {p: {g: n for g, n in GATES[p].items() if g not in MUSKIT_GATES} for p in PAIRS}
assert UNK == {"b08": {"crz": 2}, "b23": {}, "b24": {}, "b25": {"cp": 3}, "b40": {}, "b43": {}}
assert set(GATES["b08"]) == {"crz"}
# b25: Muskit's Replace/Remove mutants that also lost cp gates (run 1)
g25 = json.load(open(os.path.join(B4O, "muskit", "bugs4q_b25.rep1.gen.json")))["mutants"]
RR = [m for m in g25 if m["cat"] in ("ReplaceMutations", "RemoveMutations")]
assert all(m["qasm"].count("\ncp(") == 3 for m in g25 if m["cat"] == "AddMutations")
CPLOST = sum(m["qasm"].count("\ncp(") < 3 for m in RR)

PR = {r["key"]: r for r in jl(os.path.join(Q37, "b4", "runs.jsonl"))}
envtxt = open(os.path.join(Q37, "env_versions.txt"), encoding="utf-8").read()
assert "Python 3.7.9" in envtxt


def qsum(p, k):
    s = open(os.path.join(Q37, "b4", "bugs4q_%s.rep%d.log" % (p, k)), encoding="utf-8", errors="replace").read()
    return {x: int(re.search(r"^   - %s: (\d+)" % x, s, re.M).group(1)) for x in ("all", "killed", "survived", "incompetent", "timeout")}


KB = list(csv.DictReader(open(os.path.join(Q37, "kills_b4.csv"))))
assert all(r["outcome"] in ("AssertionError", "CircuitError", "NameError") for r in KB)
CR = Counter(r["circuit"][7:] for r in KB if r["outcome"] != "AssertionError")
for p in PAIRS:
    assert all(PR["bugs4q_%s|%d" % (p, k)]["status"] == "finished" for k in (1, 2, 3))
    q = qsum(p, 1)
    assert all(qsum(p, k) == q for k in (2, 3)) and q["timeout"] == 0
    assert q["all"] == q["killed"] + q["survived"] + q["incompetent"]
    assert sum(1 for r in KB if r["circuit"] == "bugs4q_" + p) == q["killed"]
    CNT[("QMutPy", p)] = dict(gen=q["all"], inc=q["incompetent"], crash=CR[p], inv=q["incompetent"] + CR[p], filt=0,
                              exe=q["all"] - q["incompetent"] - CR[p], killed=q["killed"] - CR[p], mutpy_killed=q["killed"])
for d in CNT.values():
    assert d["gen"] == d["inv"] + d["filt"] + d["exe"] and d["killed"] <= d["exe"]

TOT = {}
for t in TOOLS:
    ps = MPAIRS if t == "Muskit" else PAIRS
    TOT[t] = {k: sum(CNT[(t, p)].get(k, 0) for p in ps) for k in ("gen", "inv", "filt", "exe", "killed", "inc", "crash", "mutpy_killed")}
    TOT[t]["n"] = len(ps)
    TOT[t]["score"] = 100.0 * TOT[t]["killed"] / TOT[t]["exe"]
TOT["QMutPy"]["mutpy_score"] = 100.0 * TOT["QMutPy"]["mutpy_killed"] / (TOT["QMutPy"]["exe"] + TOT["QMutPy"]["crash"])
MKR = sorted(sum(MK[p][k] for p in MPAIRS) for k in range(3))
assert (TOT["qtest"]["gen"], TOT["qtest"]["filt"], TOT["qtest"]["exe"], TOT["qtest"]["killed"]) == (1511, 464, 1047, 777)
assert (TOT["Muskit"]["gen"], TOT["Muskit"]["inv"], TOT["Muskit"]["killed"]) == (1120, 20, 541)
assert (TOT["QMutPy"]["gen"], TOT["QMutPy"]["inc"], TOT["QMutPy"]["crash"], TOT["QMutPy"]["mutpy_killed"]) == (837, 16, 55, 531)
# qtest survivors: only on b40, all diagnosed as phase-only changes
assert [p for p in PAIRS if CNT[("qtest", p)]["exe"] > CNT[("qtest", p)]["killed"]] == ["b40"]
assert set(SURVWHY["b40"]) == {"weak_assertion_phase_blind"}

RM, RQ = json.load(open(os.path.join(RB, "muskit.json"))), json.load(open(os.path.join(RB, "qmutpy.json")))
for p in PAIRS:
    assert RQ[p]["n"] == CNT[("QMutPy", p)]["gen"]
    assert RQ[p]["error"] == CNT[("QMutPy", p)]["inv"]           # the mutants that cannot be built are exactly the invalid ones
for p in MPAIRS:
    for k in ("1", "2", "3"):
        r = RM[p][k]
        assert r["error"] == 0 and len(r["operator"]) + len(r["state"]) + r["no"] + r["width"] == CNT[("Muskit", p)]["exe"]
assert RM["b08"] == {}
EQ = {("qtest", p): str(BUG[p]["mutants_equivalent_to_buggy_operator"]) for p in PAIRS}
for p in PAIRS:
    EQ[("QMutPy", p)] = str(len(RQ[p]["operator"]))
    if p == "b08":
        EQ[("Muskit", p)] = "&ndash;"
    else:
        v = sorted({len(RM[p][k]["operator"]) for k in ("1", "2", "3")})
        EQ[("Muskit", p)] = str(v[0]) if len(v) == 1 else "%d&ndash;%d" % (v[0], v[-1])
HIT = {t: [p for p in PAIRS if EQ[(t, p)] not in ("0", "&ndash;")] for t in TOOLS}
assert HIT == {"qtest": ["b23", "b24"], "Muskit": ["b24", "b43"], "QMutPy": ["b24"]}
assert [len(RM["b43"][k]["operator"]) for k in ("1", "2", "3")] == [0, 0, 1]
TRI = {}
for line in open(os.path.join(ROOT, "results", "BENCHMARK_RESULTS.md"), encoding="utf-8"):
    m = re.match(r"\| (\d+) \| (.+?) \| (incompatible|excluded|tested \((b\d\d)\)) \|", line)
    if m:
        TRI[int(m.group(1))] = (m.group(2), m.group(3).split(" ")[0], m.group(4))
assert sorted(TRI) == list(range(1, 44))
NTRI = Counter(v[1] for v in TRI.values())
assert NTRI == {"incompatible": 35, "excluded": 2, "tested": 6}
assert [v[2] for k, v in sorted(TRI.items()) if v[1] == "tested"] == PAIRS
assert [v[0] for k, v in sorted(TRI.items()) if v[1] == "excluded"] == ["SE QPE", "SE Grover"]
# the 35 not-circuit-bug pairs, grouped by the reason in the triage table (row numbers)
CATS = ["API misuse", "simulator or transpiler settings", "measurement or reset mid-circuit", "drawing"]
CAT = {CATS[0]: [1, 2, 4, 5, 10, 11, 12, 13, 14, 15, 28, 29, 32, 35, 36, 39, 42], CATS[1]: [3, 6, 7, 9, 16, 18, 30, 38],
       CATS[2]: [17, 19, 31, 34, 37, 41], CATS[3]: [20, 21, 22, 26]}
assert sorted(sum(CAT.values(), [])) == sorted(k for k, v in TRI.items() if v[1] == "incompatible")
CATEX = {CATS[0]: "<code>assign_parameters</code>", CATS[1]: "a coupling map", CATS[2]: "teleportation with feed-forward", CATS[3]: "<code>plot_histogram</code>"}
_bm = open(os.path.join(ROOT, "results", "BENCHMARK_RESULTS.md"), encoding="utf-8").read()
for row, word in ((11, "assign_parameters"), (6, "coupling map"), (19, "feed-forward"), (26, "plotting"), (20, "drawing")):
    assert re.search(r"^\| %d \| .*%s" % (row, word), _bm, re.M), row
assert "fixed circuit peaks at index 2 (p=0.48)" in _bm and "theta*2^3=6.24" in _bm and "P(anc=000)=0.035" in _bm
assert "| 44-52 | Q#(2) and Cirq(7) | out of scope" in _bm
_bq = open(os.path.join(ROOT, "tests", "benchmarks", "_bugs4q.py"), encoding="utf-8").read()
assert "c.h(0)\n    c.h(1) if v == \"buggy\" else c.x(1)\n    c.cx(0, 1)" in _bq          # the b24 example
SRC = {v[2]: v[0] for v in TRI.values() if v[1] == "tested"}
assert SRC == {"b08": "Terra #5580", "b23": "SO ccx order", "b24": "SO 2 entangled qubits", "b25": "SO QFT", "b40": "SE page9", "b43": "SE_2 Bell q-sphere"}
SRCTXT = {"b08": "Terra #5580", "b23": "Stack Overflow", "b24": "Stack Overflow", "b25": "Stack Overflow",
          "b40": "Stack Exchange", "b43": "Stack Exchange"}
# what each test checks (tests/benchmarks/test_bugs4q_<pair>.py; the assert of each file is checked below)
CHECK = {"b08": "the full operator (all inputs)", "b23": "output |011&gt; with probability 1",
         "b24": "output state (|01&gt;+|10&gt;)/&radic;2", "b25": "output state = DFT of the input (taken from the fixed script)",
         "b40": "each of the 16 outcomes has probability 1/16 (probabilities only)", "b43": "output state (|01&gt;+|10&gt;)/&radic;2"}
ASSERT = {"b08": "assert np.allclose(U, np.diag(ref)", "b23": "assert p[0b011] > 1 - 1e-9", "b24": "assert abs(abs(np.vdot(ref, sv))",
          "b25": "assert abs(abs(np.vdot(F @ psi, Statevector(circ).data))", "b40": "assert np.allclose(p, 1 / 16", "b43": "assert abs(abs(np.vdot(ref, sv))"}
for p in PAIRS:
    assert ASSERT[p] in open(os.path.join(ROOT, "tests", "benchmarks", "test_bugs4q_%s.py" % p), encoding="utf-8").read(), p
BUGDESC = {"b08": "both crz gates: control and target swapped", "b23": "ccx: control and target swapped", "b24": "h instead of x on qubit 1",
           "b25": "QFT instead of inverse QFT", "b40": "the 4 Hadamards are missing", "b43": "x on the wrong qubit (input label 01 instead of 10)"}

fig, ax = plt.subplots(figsize=(7.4, 1.8))
w = 0.26
for i, t in enumerate(TOOLS):
    xs, ys = [], []
    for j, p in enumerate(PAIRS):
        if (t, p) in CNT:
            xs.append(j + (i - 1) * w); ys.append(100.0 * CNT[(t, p)]["killed"] / CNT[(t, p)]["exe"])
    ax.bar(xs, ys, w, color=TC[t], label=t)
ax.text(0, 4, "no result", ha="center", fontsize=6.5, color=TC["Muskit"], rotation=90, va="bottom")
ax.set_xticks(range(len(PAIRS))); ax.set_xticklabels(PAIRS, fontsize=8); ax.set_ylim(0, 105)
ax.set_ylabel("killed / executed (%)", fontsize=8); ax.tick_params(axis="y", labelsize=7.5)
ax.legend(fontsize=7, frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.18))
for sp in ("top", "right"):
    ax.spines[sp].set_visible(False)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "y4_pairs.png"), dpi=200); plt.close(fig)

H = []
W = H.append
W("<h2>Y.4 Real faults (Bugs4Q)</h2>")
W('<p class="q"><b>Question.</b> On real bugs, how many mutants does each tool produce, run and kill, and does any mutant '
  'reproduce the real bug?</p>')
W("<ul><li><b>Bugs4Q</b> lists real bugs from Qiskit users as <b>pairs</b>: the buggy program and its fixed version, taken from "
  "Qiskit GitHub issues, Stack Overflow and Stack Exchange. %d pairs use Qiskit (9 more use Cirq or Q#, out of scope).</li>"
  "<li><b>Why only 6 of the %d.</b> %d are not gate bugs: %s. %d (QPE, Grover) dropped: their fixed version gives a wrong "
  "result in our port.</li>"
  "<li><b>How a pair is used</b>, e.g. b24: the fixed circuit is <code>h(0); x(1); cx(0,1)</code>; the buggy one has "
  "<code>h(1)</code> instead of <code>x(1)</code>. We wrote a test from the intended result: output state (|01&gt;+|10&gt;)/&radic;2. "
  "It passes on the fixed circuit and fails on the buggy one (true for all 6 pairs). Each tool mutates the fixed circuit; the "
  "test judges every mutant (killed = test fails).</li></ul>"
  % (len(TRI), len(TRI), NTRI["incompatible"], ", ".join("%d %s" % (len(CAT[c]), c) for c in CATS), NTRI["excluded"]))
W("<table><tr><th>pair</th><th>source</th><th>the real bug (buggy vs fixed)</th><th>the test checks</th>"
  "<th>mutants identical to the real bug<br>qtest / Muskit (min&ndash;max of 3 runs) / QMutPy</th></tr>")
for p in PAIRS:
    W("<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (p, SRCTXT[p], BUGDESC[p], CHECK[p], " / ".join(EQ[(t, p)] for t in TOOLS)))
W("</table>")
MULTI = ["b08", "b25", "b40"]
ONE = [p for p in PAIRS if p not in MULTI]
assert all(EQ[(t, p)] in ("0", "&ndash;") for t in TOOLS for p in MULTI)
NHIT = {t: sum(EQ[(t, p)] not in ("0", "&ndash;") for p in ONE) for t in TOOLS}
assert NHIT == {"qtest": 2, "Muskit": 2, "QMutPy": 1} and EQ[("Muskit", "b43")] == "0&ndash;1"
W('<p class="main">A mutant is <b>one</b> small change. %d of the 6 real bugs (%s) are <b>2 or more</b> changes, so no tool can '
  'produce them.</p>' % (len(MULTI), ", ".join(MULTI)))
# the qubit gap (b43) and why it matters little: results/rerun_2026-12_y4/b43_coupling.json (b43_coupling.py, qtest env)
CP = json.load(open(os.path.join(RB, "b43_coupling.json")))
assert CP["fixed"] == [["x", [1]], ["h", [0]], ["cx", [0, 1]]] and CP["buggy"] == [["x", [0]], ["h", [0]], ["cx", [0, 1]]]
assert CP["buggy_test"] == "killed" and len(CP["deletion"]) == 1 and CP["deletion"][0]["test"] == "killed"
NINS = len(CP["insertion"]); NINSK = sum(x["test"] == "killed" for x in CP["insertion"])
SURV = [x for x in CP["insertion"] if x["test"] == "survived"]
assert (NINS, NINSK) == (4, 3) and SURV[0]["circuit"] == [["x", [1]], ["h", [0]], ["x", [0]], ["cx", [0, 1]]]
assert EQ[("qtest", "b23")] == "1" and EQ[("qtest", "b43")] == "0"
# the other tools' operators: none changes a gate's qubits
assert '"Add", "Remove", "Replace"' in open(os.path.join(B4O, "scripts", "muskit_gen.py")).read()
assert 'OPS = ["QGD", "QGI", "QGR", "QMD", "QMI", "--show-mutants"]' in open(os.path.join(Q37, "run_qmutpy37.py")).read()
assert NINS - NINSK == 1
W('<p class="main"><b>Gap: qtest never moves a gate to another qubit</b>; it only reorders the qubits of a multi-qubit gate (b23). '
  'So it cannot make b43, <code>x(0)</code> instead of <code>x(1)</code>. But that move = delete <code>x(1)</code> + insert '
  '<code>x(0)</code>; qtest makes both, and the test kills the deletion and %d of the %d insertions (the one right after <code>h(0)</code> survives: <code>x</code> does not change the |+&rang; state that <code>h(0)</code> makes). '
  'Muskit and QMutPy cannot change a gate&#39;s qubits at all (Muskit&#39;s one b43 match is an added <code>rxx(&pi;)</code>, '
  'whose angle is random).</p>' % (NINSK, NINS))
assert RM["b43"]["3"]["operator"] == ["AddMutations/34AddGate_rxx_inGap_2_.py"]
W("<table><tr><th>tool</th><th>pairs</th><th>generated</th><th>invalid</th><th>filtered</th><th>executed</th>"
  "<th>killed</th><th>score</th></tr>")
for t in TOOLS:
    d = TOT[t]
    inv = "0 (none reported)" if t == "qtest" else ("%d (%d incompetent + %d crash)" % (d["inv"], d["inc"], d["crash"]) if t == "QMutPy" else "%d" % d["inv"])
    kl = "%d&ndash;%d" % (MKR[0], MKR[-1]) if t == "Muskit" else "%d" % d["killed"]
    sc = ("%.1f&ndash;%.1f%%" % (100.0 * MKR[0] / d["exe"], 100.0 * MKR[-1] / d["exe"])) if t == "Muskit" else "%.1f%%" % d["score"]
    W("<tr><td>%s</td><td>%d</td><td>%d</td><td>%s</td><td>%d</td><td>%d</td><td>%s</td><td>%s</td></tr>"
      % (t, d["n"], d["gen"], inv, d["filt"], d["exe"], kl, sc))
W("</table>")
W("<ol>")
W("<li><b>Muskit, b08: no result.</b> The circuit has only <code>crz</code> gates, which are not in Muskit&#39;s gate list. Muskit "
  "finds 0 gates and its generator never ends (stopped at 900 s).</li>")
sc = lambda t, p: CNT[(t, p)]["killed"] / CNT[(t, p)]["exe"]
assert all(sc(t, "b40") < min(sc(t, p) for p in PAIRS if (t, p) in CNT and p != "b40") for t in TOOLS)
W("<li><b>b40</b>: the test checks only probabilities; qtest reports all %d of its survivors as phase-only changes.</li>"
  % sum(SURVWHY["b40"].values()))
W("</ol>")
W('<figure><img src="figures/y4_pairs.png"><figcaption>Figure Y.4: score per pair.</figcaption></figure>')

CSS = """
@page { size: A4 portrait; margin: 11mm 13mm; }
body { font-family: 'Segoe UI', Arial, sans-serif; color: #222; font-size: 10pt; }
h2 { font-size: 14pt; margin: 0 0 6px; }
table { border-collapse: collapse; width: 100%; margin: 6px 0 2px; font-size: 8.6pt; }
table.small { width: 45%; font-size: 8.2pt; }
table.small td, table.small th { padding: 1px 5px; }
tr { break-inside: avoid; }
th { background: #eee; text-align: left; padding: 3px 5px; border: 1px solid #999; }
td { padding: 2px 5px; border: 1px solid #999; vertical-align: top; }
.note { font-size: 8.2pt; color: #444; margin: 2px 0 8px; }
ul { margin: 2px 0 4px 18px; padding: 0; } ol { margin: 2px 0 4px 18px; padding: 0; } li { margin: 3px 0; }
.q { margin: 4px 0; }
figure { margin: 6px 0 8px; text-align: center; break-inside: avoid; }
figure img { max-width: 82%; }
figcaption { font-size: 8.5pt; font-style: italic; color: #555; text-align: center; }
.main { margin: 6px 0 8px; }
code { font-size: 8pt; background: #f3f3f3; padding: 0 2px; }
"""
html = '<!doctype html><html><head><meta charset="utf-8"><title>Y.4 Real faults</title><style>%s</style></head><body>%s</body></html>' % (CSS, "\n".join(H))
hp = os.path.join(HERE, "y4_page.html")
open(hp, "w", encoding="utf-8").write(html)
pdf = os.path.join(HERE, "y4_page.pdf")
_before = os.path.getmtime(pdf) if os.path.exists(pdf) else 0
subprocess.run([r"C:\Program Files\Google\Chrome\Application\chrome.exe", "--headless", "--disable-gpu", "--no-pdf-header-footer",
                "--print-to-pdf=" + pdf, "file:///" + hp.replace("\\", "/").replace(" ", "%20")], check=True, timeout=120)
assert os.path.getmtime(pdf) > _before, "y4_page.pdf not rewritten: close it in the PDF viewer and run again"
for t in TOOLS:
    print(t, TOT[t])
print("muskit kill range", MKR, "cp lost b25", CPLOST, "of", len(RR), "EQ", EQ)
print("wrote", pdf)
