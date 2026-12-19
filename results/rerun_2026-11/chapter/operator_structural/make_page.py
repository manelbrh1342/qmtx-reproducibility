"""Builds operator_structural.pdf: operator test cases (weak and strong) then structural test cases (loose and exact)
on the 9 Part A circuits, in the same form as the behavioural scores of x1_page.pdf (table + vertical bar chart).
QMutPy runs on Python 3.7 (its insertion operators do not compile under 3.8); its crashing mutants count as invalid.
Every number is read from saved files:
  operator:   rerun_2026-12_dropequiv/operator/*.txt (qtest, after drop_equivalent), partA_operator/muskit/muskit_operator_seed0.csv (Muskit, same
              seed-0 generation as x1_page)
  structural: partA_structural/counts.jsonl (repetition 1, qtest and Muskit)
  QMutPy:     partA_qmutpy_py37/{operator,structural}_paired.csv (pair_oracles.py: the strong/exact run's mutants judged
              by both oracles), checked against partA_qmutpy_py37/{operator,structural}/*.txt
Run: python results/rerun_2026-11/chapter/operator_structural/make_page.py   (needs matplotlib and Chrome)"""
import csv, json, os, re, subprocess, sys
from collections import Counter
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..")))
import op_update          # qtest operator results after drop_equivalent (2026-12-18 rerun)
FIG = os.path.join(HERE, "figures")
os.makedirs(FIG, exist_ok=True)
CIRCS = ["bell", "qrng", "ghz", "dj", "grover", "qft", "param", "vqc", "shor"]
hdr = re.compile(r"^\s+- \[#\s*(\d+)\] (\w+) ")
plus = re.compile(r"^\+\s*(\d+): ?(.*)$")

Q37 = os.path.join(R, "partA_qmutpy_py37")


def qmutpy_row(suite, kind):
    """QMutPy (Python 3.7) summed over the 9 circuits: crashes (kills that are not an AssertionError) count as invalid."""
    pat = {"operator": "%s_operator_%s.txt", "structural": "%s_structural_%s.txt"}[suite]
    t = Counter()
    for c in CIRCS:
        txt = open(os.path.join(Q37, suite, pat % (c, kind)), encoding="utf-8", errors="replace").read()
        for key in ("all", "incompetent", "killed", "timeout"):
            t[key] += int(re.search(r"^   - %s: (\d+)" % key, txt, re.M).group(1))
    assert t["timeout"] == 0
    kills = [r for r in csv.DictReader(open(os.path.join(Q37, "killed_rerun_%s.csv" % suite))) if r["oracle"] == kind]
    assert len(kills) == t["killed"]
    crash = sum(r["outcome"] != "AssertionError" for r in kills)
    inv = t["incompetent"] + crash
    return ("QMutPy", t["all"], "%d (%d + %d crash)" % (inv, t["incompetent"], crash), 0, t["all"] - inv, t["killed"] - crash)


QPAIR = list(csv.DictReader(open(os.path.join(Q37, "operator_paired.csv"))))


def qmutpy_paired(kind):
    """QMutPy operator row from operator_paired.csv: the strong run's mutants judged by both oracles (pair_oracles.py)."""
    gen = len(QPAIR)
    inc = sum(r["strong"] == "incompetent" for r in QPAIR)
    crash = sum(r["strong"] == "crash" for r in QPAIR)
    exe = gen - inc - crash
    return ("QMutPy", gen, "%d (%d + %d crash)" % (inc + crash, inc, crash), 0, exe, sum(r[kind] == "killed" for r in QPAIR))


QSPAIR = list(csv.DictReader(open(os.path.join(Q37, "structural_paired.csv"))))


def qmutpy_struct_paired(v):
    """QMutPy structural row from structural_paired.csv: the exact run's mutants judged by exact ("strong") and loose ("weak")."""
    k = {"exact": "strong", "loose": "weak"}[v]
    inc = sum(r["strong"] == "incompetent" for r in QSPAIR)
    crash = sum(r["strong"] == "crash" for r in QSPAIR)
    return ("QMutPy", len(QSPAIR), "%d (%d + %d crash)" % (inc + crash, inc, crash), 0, len(QSPAIR) - inc - crash,
            sum(r[k] == "killed" for r in QSPAIR))


def qtest_from_txt(path_of):
    t = Counter()
    for c in CIRCS:
        s = open(path_of(c), encoding="utf-8", errors="replace").read()
        for key, pat in (("gen", r"Total Generated\s*:\s*(\d+)"), ("filt", r"Filtered Out \(Pre-Oracle\)\s*:\s*(\d+)"),
                         ("exe", r"Executed Mutants\s*:\s*(\d+)"), ("kil", r"Killed Mutants\s*:\s*(\d+)")):
            t[key] += int(re.search(pat, s).group(1))
        for r, n in re.findall(r"^\s+- (\w+)\s*:\s*(\d+)\s*$", s.split("Survived Mutants")[-1] if False else "", re.M):
            pass
        m = re.search(r"By reason:\s*(.*)", s)
        if m:
            for lab, n in re.findall(r"(\w+):\s*(\d+)", m.group(1)):
                t["s:" + lab] += int(n)
    return t


OP = os.path.join(R, "partA_operator")
ROWS = {}
for k in ("strong", "weak"):
    q = qtest_from_txt(lambda c: op_update.op_txt(c, k))
    mrows = list(csv.DictReader(open(os.path.join(OP, "muskit", "muskit_operator_seed0.csv"))))
    ok = [r for r in mrows if r["strong"] != "error"]
    ROWS[("operator", k)] = [("qtest", q["gen"], 0, q["filt"], q["exe"], q["kil"]),
                             ("Muskit", len(mrows), len(mrows) - len(ok), 0, len(ok), sum(r[k] == "killed" for r in ok)),
                             qmutpy_paired(k)]
    if k == "strong":
        q_strong_surv = {lab[2:]: n for lab, n in q.items() if lab.startswith("s:")}

cnt = {}
for line in open(os.path.join(R, "partA_structural", "counts.jsonl")):
    r = json.loads(line)
    tool, c, v, rep = r["key"].split("|")
    if rep == "1" and r["status"] == "finished":
        cnt[(tool, c, v)] = r["counts"]


def ssum(tool, v):
    t = Counter()
    n = 0
    for c in CIRCS:
        d = cnt.get((tool, c, "structural_" + v))
        if d:
            n += 1
            for key in ("generated", "invalid", "filtered", "executed", "killed"):
                t[key] += d[key]
    return t, n


for v in ("loose", "exact"):
    q, _ = ssum("qtest", v)
    m, mk_n = ssum("muskit", v)
    ROWS[("structural", v)] = [("qtest", q["generated"], 0, q["filtered"], q["executed"], q["killed"]),
                               ("Muskit", m["generated"], m["invalid"], 0, m["executed"], m["killed"]),
                               qmutpy_struct_paired(v)]
    assert qmutpy_struct_paired(v)[1:] == qmutpy_row("structural", "exact")[1:5] + (qmutpy_struct_paired(v)[5],)
assert mk_n == 8

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
STYLE = [("qtest", "#2b6cb0", None, "white"), ("Muskit", "#dd883d", None, "white"), ("QMutPy", "#7a68b3", None, "white")]


def chart(kind, variants, fname):
    fig, ax = plt.subplots(figsize=(7.2, 2.9))
    w = 0.25
    for i, (lab, col, hat, edge) in enumerate(STYLE):
        xs, vals = [], []
        for j, v in enumerate(variants):
            row = ROWS[(kind, v)][i]
            xs.append(j + (i - 1) * w)
            vals.append(100.0 * row[5] / row[4])
        ax.bar(xs, vals, width=w, color=col, hatch=hat, edgecolor=edge, linewidth=0.5, label=lab)
        for x, val in zip(xs, vals):
            ax.text(x, val + 1.5, "%.1f" % val, ha="center", fontsize=7)
    ax.set_xticks(range(len(variants))); ax.set_xticklabels(["%s oracle" % v for v in variants])
    ax.set_ylim(0, 112); ax.set_ylabel("score (%)")
    ax.legend(ncol=3, fontsize=7.5, frameon=False, loc="upper center", bbox_to_anchor=(0.5, 1.17))
    fig.text(0.01, 0.01, "Tools generate different mutants, so scores are shown per tool and are not a ranking.", fontsize=6.5, color="#666")
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(os.path.join(FIG, fname), dpi=200); plt.close(fig)


chart("operator", ("strong", "weak"), "operator.png")
chart("structural", ("exact", "loose"), "structural.png")

H = []
W = H.append


def table(kind, variants, filt_hdr="filtered (duplicates only)"):
    W("<table><tr><th>oracle</th><th>tool</th><th>generated</th><th>invalid</th><th>%s</th><th>executed</th>" % filt_hdr +
      "<th>killed</th><th>score</th></tr>")
    for v in variants:
        for tool, gen, inv, filt, exe, kil in ROWS[(kind, v)]:
            W("<tr><td>%s</td><td>%s</td><td>%d</td><td>%s</td><td>%d</td><td>%d</td><td>%d</td><td>%.1f%%</td></tr>" % (
                v, tool, gen, str(inv), filt, exe, kil, 100.0 * kil / exe))
    W("</table>")


qs = ROWS[("operator", "strong")][0]
W("<h2>Operator tests</h2>")
W('<p class="d"><b>Strong</b>: the full matrix equals the expected one (up to global phase). '
  '<b>Weak</b>: the size of every matrix entry equals the expected one (signs and phases ignored).</p>')
table("operator", ("strong", "weak"), "filtered")
assert q_strong_surv.get("equivalent_circuit", 0) + q_strong_surv.get("global_phase", 0) == qs[4] - qs[5]
assert q_strong_surv == {"global_phase": qs[4] - qs[5]}      # every strong survivor of qtest is a global-phase mutant
W('<p class="note">qtest&#39;s %d strong survivors are its global-phase mutants: their matrix equals the original up to global phase, which the strong oracle ignores.</p>' % (qs[4] - qs[5]))
W('<figure><img src="figures/operator.png"><figcaption>Figure X.1c: score per tool, operator tests.</figcaption></figure>')

# per-operator weak-operator kills: qtest from scripts/qtest_by_operator_os.py, Muskit from its CSV
QOP = {o: Counter(t) for o, t in json.load(open(os.path.join(HERE, "qtest_by_operator_op.json"))).items()}  # operator test: duplicates and equivalent mutants removed; missing key = 0
QOPS = {o: Counter(t) for o, t in json.load(open(os.path.join(HERE, "qtest_by_operator_os.json"))).items()}  # duplicates only (structural test)
assert sum(t["executed"] for t in QOP.values()) == qs[4] and sum(t["op_weak"] for t in QOP.values()) == ROWS[("operator", "weak")][0][5]
qi = QOP["gate_insertion"]
qrd = [sum(QOP[o][k] for o in ("replacement", "deletion")) for k in ("op_weak", "executed")]
mk = [r for r in csv.DictReader(open(os.path.join(OP, "muskit", "muskit_operator_seed0.csv"))) if r["weak"] != "error"]
mi = [sum(r["weak"] == "killed" for r in mk if r["cat"] == "Add"), sum(r["cat"] == "Add" for r in mk)]
mrd = [sum(r["weak"] == "killed" for r in mk if r["cat"] != "Add"), sum(r["cat"] != "Add" for r in mk)]
# Weak operator oracle: its blind spot, counted on each tool's mutants (the same mutants judged by both oracles).
# A weak kill implies a strong kill (different entry sizes -> different matrices), so "strong kills, weak misses" =
# strong kills - weak kills for qtest and Muskit; QMutPy is paired by construction (operator_paired.csv).
assert not [r for r in mk if r["weak"] == "killed" and r["strong"] != "killed"]
assert not [r for r in QPAIR if r["weak"] == "killed" and r["strong"] != "killed"]
rq, rm, rp = ROWS[("operator", "strong")], ROWS[("operator", "weak")], None
miss = {t: rq[i][5] - rm[i][5] for i, t in enumerate(("qtest", "Muskit", "QMutPy"))}
exe = {t: rq[i][4] for i, t in enumerate(("qtest", "Muskit", "QMutPy"))}
# insertions vs deletions and replacements: share of executed mutants that the weak oracle kills
qp_ins = [r for r in QPAIR if r["op"] in ("QGI", "QMI") and r["strong"] in ("killed", "survived")]
qp_rd = [r for r in QPAIR if r["op"] in ("QGR", "QGD", "QMD") and r["strong"] in ("killed", "survived")]
ins_rate = [100.0 * qi["op_weak"] / qi["executed"], 100.0 * mi[0] / mi[1], 100.0 * sum(r["weak"] == "killed" for r in qp_ins) / len(qp_ins)]
rd_rate = [100.0 * qrd[0] / qrd[1], 100.0 * mrd[0] / mrd[1], 100.0 * sum(r["weak"] == "killed" for r in qp_rd) / len(qp_rd)]
ins_share = [100.0 * qi["executed"] / exe["qtest"], 100.0 * mi[1] / exe["Muskit"], 100.0 * len(qp_ins) / exe["QMutPy"]]
# the example, recomputed: Bell with z inserted on qubit 0 before h(0)
import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Operator
import sys
sys.path.insert(0, os.path.abspath(os.path.join(R, "..", "..")))
from bench import common
from bench.circuits_src.bell import build as bell
ex = bell(); ex.data.insert(0, ex.data[0].replace(operation=__import__("qiskit").circuit.library.ZGate()))
assert [i.operation.name for i in ex.data] == ["z", "h", "cx"]
ob, oe = Operator(bell()).data, Operator(ex).data
assert np.allclose(np.abs(ob), np.abs(oe))
nflip = int(np.sum(np.isclose(oe, -ob) & ~np.isclose(ob, 0)))
try:
    common.check_operator("bell", "weak", ex); weak_ex = "passes"
except AssertionError:
    weak_ex = "fails"
try:
    common.check_operator("bell", "strong", ex); strong_ex = "passes"
except AssertionError:
    strong_ex = "fails"
assert (weak_ex, strong_ex) == ("passes", "fails")
f = lambda x: "%.0f%%" % x
W('<p class="expl"><b>Why QMutPy has the highest weak score, and why that does not make it the better tool.</b> '
  'The weak oracle compares only the size of each matrix entry, so it is blind to a change of sign or phase. Example (Bell): '
  'inserting <code>z(0)</code> before <code>h(0)</code> flips the sign of %d of the 16 matrix entries and leaves every size '
  'unchanged; the strong oracle kills this mutant, the weak oracle lets it through. Counting such mutants, killed by the strong '
  'oracle and missed by the weak one, on each tool&#39;s executed mutants:</p>' % nflip)
W("<table class='keep'><tr><th>tool</th><th>killed by the strong oracle, missed by the weak oracle</th><th>share of executed mutants</th></tr>")
for t in ("qtest", "Muskit", "QMutPy"):
    W("<tr><td>%s</td><td>%d of %d</td><td>%.1f%%</td></tr>" % (t, miss[t], exe[t], 100.0 * miss[t] / exe[t]))
W("</table>")
W('<p class="expl">qtest&#39;s mutants expose the most of the weak oracle&#39;s blind spot, QMutPy&#39;s the least: its higher weak '
  'score means its mutants reveal fewer of the oracle&#39;s weaknesses. This is mostly explained by insertions: the weak oracle '
  'kills only %s to %s of inserted gates (qtest %s, Muskit %s, QMutPy %s) but %s to %s of deletions and replacements, and '
  'insertions are %s of QMutPy&#39;s executed mutants against %s of qtest&#39;s and %s of Muskit&#39;s.</p>' % (
      f(min(ins_rate)), f(max(ins_rate)), f(ins_rate[0]), f(ins_rate[1]), f(ins_rate[2]), f(min(rd_rate)), f(max(rd_rate)),
      f(ins_share[2]), f(ins_share[0]), f(ins_share[1])))

W('<h2 class="pb">Structural tests</h2>')
W('<p class="d"><b>Exact</b>: the full gate list (names, qubits, angles). <b>Loose</b>: qubit count, gate counts and depth.</p>')
table("structural", ("exact", "loose"))
W('<p class="note">Muskit: not run on Shor (its QASM reload renames Shor&#39;s custom gates), so its rows cover 8 circuits.</p>')
W('<figure><img src="figures/structural.png"><figcaption>Figure X.1d: score per tool, structural tests.</figcaption></figure>')

# qtest loose survivors by operator, from qtest&#39;s own reports (repetition 1)
LS = Counter()
for c in CIRCS:
    for line in open(os.path.join(R, "partA_structural", "qtest", "%s_structural_loose.txt" % c), encoding="utf-8", errors="replace"):
        m = re.match(r"^    - (\w+) at ", line)
        if m:
            LS[m.group(1)] += 1
ql = ROWS[("structural", "loose")][0]
assert sum(LS.values()) == ql[4] - ql[5] and set(LS) == {"qubit_swap", "param_negation", "param_perturbation"}
for o in LS:
    assert LS[o] == QOPS[o]["executed"], o   # every mutant of these operators survives
W('<p class="expl"><b>Loose oracle:</b> qtest has 3 operators that Muskit and QMutPy do not have: '
  'qubit swap (<code>cx(0,1)</code> &rarr; <code>cx(1,0)</code>), parameter negation (<code>ry(0.5,0)</code> &rarr; '
  '<code>ry(-0.5,0)</code>) and parameter perturbation (<code>ry(0.5,0)</code> &rarr; <code>ry(0.51,0)</code>). '
  'They keep the same gates, so qubit count, gate counts and depth do not change. All %d qtest survivors come from them '
  '(%d + %d + %d). Muskit and QMutPy only add, delete or replace gates, which changes a gate count, so the loose oracle kills all '
  'their mutants. The exact oracle kills all %d.</p>' % (ql[4] - ql[5], LS["qubit_swap"], LS["param_negation"], LS["param_perturbation"], ql[4] - ql[5]))

CSS = """
@page { size: A4 portrait; margin: 13mm 13mm; }
body { font-family: 'Segoe UI', Arial, sans-serif; color: #222; font-size: 10pt; }
h2 { font-size: 14pt; margin: 0 0 6px; }
.pb { margin-top: 18px; }
.d { margin: 2px 0 6px; }
table { border-collapse: collapse; width: 100%; margin: 6px 0 2px; font-size: 8.8pt; }
tr { break-inside: avoid; }
th { background: #eee; text-align: left; padding: 3px 6px; border: 1px solid #999; }
td { padding: 3px 6px; border: 1px solid #999; vertical-align: top; }
.note { font-size: 8.2pt; color: #444; margin: 2px 0 8px; }
figure { margin: 6px 0 10px; text-align: center; break-inside: avoid; }
figure img { max-width: 100%; }
.expl { font-size: 9pt; margin: 4px 0 8px; }
table.keep { break-inside: avoid; }
.expl code { font-family: Consolas, monospace; font-size: 8.5pt; }
figcaption { font-size: 8.5pt; font-style: italic; color: #555; text-align: center; }
"""
html = '<!doctype html><html><head><meta charset="utf-8"><title>Operator and structural tests</title><style>%s</style></head><body>%s</body></html>' % (CSS, "\n".join(H))
hp = os.path.join(HERE, "operator_structural.html")
open(hp, "w", encoding="utf-8").write(html)
pdf = os.path.join(HERE, "operator_structural.pdf")
subprocess.run([r"C:\Program Files\Google\Chrome\Application\chrome.exe", "--headless", "--disable-gpu", "--no-pdf-header-footer",
                "--print-to-pdf=" + pdf, "file:///" + hp.replace("\\", "/").replace(" ", "%20")], check=True, timeout=120)
for key, rows in ROWS.items():
    print(key, [(r[0], r[4], r[5], round(100.0 * r[5] / r[4], 1)) for r in rows])
print("wrote", pdf)
