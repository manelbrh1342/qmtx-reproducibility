"""Builds y2_page.pdf: section Y.2 (time on MQT Bench, 3 to 5 qubits), with the X.3 method.
Every number is read from saved files and checked before it is printed:
  results/rerun_2026-12_ytime/runs/runs.jsonl  (run_y_time.py: one session, the three tools in turn on each circuit,
      each command 3 times for real and 3 times with zero mutants; every run checked against the Y.1 mutant counts)
  results/rerun_2026-12_ytime/runs/env.json    (power and CPU at each start of the driver)
  tests/benchmarks/INDEX.md                    (test type of each circuit, as Y.1)
Method (as X.3): T = wall clock of the whole command; F = the same command with zero mutants; per generated mutant =
(sum T - sum F) / sum G; T and F of a circuit = median of its 3 runs.
Run: python results/rerun_2026-11/chapter/y2_page/make_y2_page.py   (needs matplotlib and Chrome)"""
import json, os, re, statistics, subprocess
from collections import Counter, defaultdict
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
YT = os.path.join(ROOT, "results", "rerun_2026-12_ytime", "runs")
FIG = os.path.join(HERE, "figures")
os.makedirs(FIG, exist_ok=True)
TOOLS = ["qtest", "Muskit", "QMutPy"]
KEY = {"qtest": "qtest", "Muskit": "muskit", "QMutPy": "qmutpy37"}
TC = {"qtest": "#2b6cb0", "Muskit": "#dd883d", "QMutPy": "#7a68b3"}      # as in the other pages
KINDS = ["analytic", "GOLDEN"]
FAMS = "ae bv dj ghz graphstate grover qaoa qft qftentangled qnn qpeexact qpeinexact vqe_real_amp wstate".split()
ALLTAGS = ["mqt_%s_%d" % (f, n) for f in FAMS for n in (3, 4, 5)]
DROP = "mqt_grover_5"
TAGS = [t for t in ALLTAGS if t != DROP]
REPS = (1, 2, 3)
med = statistics.median

KIND = {}
for line in open(os.path.join(ROOT, "tests", "benchmarks", "INDEX.md"), encoding="utf-8"):
    m = re.match(r"- `test_(mqt_\w+)\.py`: (.*)", line)
    if m and m.group(1) in ALLTAGS:
        KIND[m.group(1)] = "GOLDEN" if m.group(2).startswith("GOLDEN") else "analytic"
assert set(KIND) == set(ALLTAGS)
CT = {k: [t for t in TAGS if KIND[t] == k] for k in KINDS}
assert (len(CT["analytic"]), len(CT["GOLDEN"])) == (29, 12)

ENV = [json.loads(l) for l in open(os.path.join(YT, "env.json"))]
assert all(e["battery"] == "2" for e in ENV)                                  # 2 = on AC power
assert len({(e["power_plan"], e["cpu"], e["when"][:10]) for e in ENV}) == 1   # driver restarted once (unplugged): same day, plan, CPU
CPU = ENV[0]["cpu"].split("@")[0].replace("11th Gen Intel(R) Core(TM) ", "Intel ").strip()
RUNS = [json.loads(l) for l in open(os.path.join(YT, "runs.jsonl"))]
assert all(r["ok"] and r["rc"] == 0 and r["battery"] == "2" for r in RUNS)
C = defaultdict(list)
for r in RUNS:
    C[(r["tool"], r["circuit"], r["mode"])].append(r)
assert all(sorted(x["rep"] for x in v) == [1, 2, 3] for v in C.values())       # each command exactly 3 times (none kept twice)
assert all(r["counts"]["generated"] == 0 for r in RUNS if r["mode"] == "null")
assert all(r["counts"] == C[(r["tool"], r["circuit"], "real")][0]["counts"] or r["tool"] == "qmutpy37"
           for r in RUNS if r["mode"] == "real" and r["tool"] != "muskit")      # qtest: identical counts in all runs
NY2 = sum(len(C[(KEY[t], c, m)]) for t in TOOLS for c in TAGS for m in ("real", "null"))
assert NY2 == 41 * 3 * 2 * 3
assert max(r["seconds"] for r in RUNS) < 900                                  # far from every cap


def cell(t, c):
    T = med(x["seconds"] for x in C[(KEY[t], c, "real")])
    F = med(x["seconds"] for x in C[(KEY[t], c, "null")])
    g = {x["counts"]["generated"] for x in C[(KEY[t], c, "real")]}
    assert len(g) == 1
    return dict(T=T, F=F, G=g.pop())


D = {(t, c): cell(t, c) for t in TOOLS for c in TAGS}
P = {}
for kind in KINDS:
    for t in TOOLS:
        v = {m: sum(D[(t, c)][m] for c in CT[kind]) for m in ("T", "F", "G")}
        v["W"] = v["T"] - v["F"]
        v["ms"] = 1000.0 * v["W"] / v["G"]
        v["runs"] = [sum(x["seconds"] for c in CT[kind] for x in C[(KEY[t], c, "real")] if x["rep"] == k) for k in REPS]
        P[(kind, t)] = v
# G is the Y.1 "generated" column
assert [P[("analytic", t)]["G"] for t in TOOLS] == [22919, 12981, 11316]
assert [P[("GOLDEN", t)]["G"] for t in TOOLS] == [23955, 19138, 13785]
QFILT = {"analytic": 4353, "GOLDEN": 2517}                                    # Y.1: qtest mutants filtered before the test
for kind in KINDS:
    ex = sum(C[("qtest", c, "real")][0]["counts"]["executed"] for c in CT[kind])
    assert P[(kind, "qtest")]["G"] - ex == QFILT[kind]

# 1. qtest is fastest, in total and per generated mutant, on every circuit, and in each of the 3 runs taken alone
for k in REPS:
    for c in TAGS:
        x = {t: [r for r in C[(KEY[t], c, "real")] if r["rep"] == k][0]["seconds"] for t in TOOLS}
        f = {t: [r for r in C[(KEY[t], c, "null")] if r["rep"] == k][0]["seconds"] for t in TOOLS}
        g = {t: D[(t, c)]["G"] for t in TOOLS}
        assert x["qtest"] < min(x["Muskit"], x["QMutPy"]), (k, c)
        assert (x["qtest"] - f["qtest"]) / g["qtest"] < min((x[t] - f[t]) / g[t] for t in ("Muskit", "QMutPy")), (k, c)
for kind in KINDS:
    for k in range(3):
        assert P[(kind, "qtest")]["runs"][k] < P[(kind, "Muskit")]["runs"][k] < P[(kind, "QMutPy")]["runs"][k]
# 2. QMutPy's own time for its mutants (MutPy's report) matches T - F: a check of the T - F method
QIN = sum(med(x["counts"]["inner_s"] for x in C[("qmutpy37", c, "real")]) for c in TAGS)
QW = sum(P[(k, "QMutPy")]["W"] for k in KINDS)
assert abs(QIN - QW) / QW < 0.02, (QIN, QW)
# 3. one run differs from another by at most this share (sums per tool and test type)
SPREAD = max((max(v["runs"]) - min(v["runs"])) / min(v["runs"]) for v in P.values())

fig, ax = plt.subplots(figsize=(7.4, 2.7))
y, ys, lab = 0, [], []
xmax = max(max(v["runs"]) for v in P.values()) * 1.36
for kind in KINDS:
    for t in TOOLS:
        v = P[(kind, t)]
        ax.barh(y, v["F"], color="#c9c9c9", height=0.7, label="fixed cost F (zero mutants)" if y == 0 else None)
        ax.barh(y, v["W"], left=v["F"], color=TC[t], height=0.7)
        for i, s in enumerate(v["runs"]):
            ax.plot([s] * 2, [y - 0.42, y + 0.42], color="#222", lw=0.9, label="total of each of the 3 runs" if (y == 0 and i == 0) else None)
        ax.text(max(v["runs"]) + xmax * 0.01, y, "%.0f s; %.1f ms per mutant" % (v["T"], v["ms"]), va="center", fontsize=7)
        ys.append(y); lab.append("%s, %s" % (kind, t)); y += 1
    y += 0.5
ax.set_yticks(ys); ax.set_yticklabels(lab, fontsize=7.5); ax.invert_yaxis(); ax.set_xlim(0, xmax)
ax.set_xlabel("seconds, sum over the circuits", fontsize=8); ax.tick_params(axis="x", labelsize=7.5)
ax.legend(fontsize=7, frameon=False, ncol=2, loc="upper center", bbox_to_anchor=(0.5, 1.14))
for sp in ("top", "right"):
    ax.spines[sp].set_visible(False)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "y2_time.png"), dpi=200); plt.close(fig)

H = []
W = H.append
W("<h2>Y.2 Time (MQT Bench, 3 to 5 qubits)</h2>")
W('<p class="q"><b>Question.</b> How long does each tool take on the same circuits and test cases, and how much of that '
  'is fixed cost rather than work on the mutants?</p>')
W("<ul>"
  "<li><b>T</b>: wall clock of the whole command, start to exit (qtest: <code>pytest</code>; QMutPy: <code>mut.py</code>; "
  "Muskit: generation + judging, two processes).</li>"
  "<li><b>F</b>, fixed cost: the same command with zero mutants (start-up, imports, set-up).</li>"
  "<li><b>Per generated mutant</b> = (&Sigma;T &minus; &Sigma;F) / &Sigma;G, G = generated (Y.1). qtest&#39;s G includes the "
  "%d / %d mutants it filters without running the test.</li>"
  "<li>The 41 circuits of Y.1. Each command 3 times, T and F = median. The three tools in turn "
  "on each circuit. %d runs, all reproducing the mutant counts of Y.1.</li></ul>"
  % (QFILT["analytic"], QFILT["GOLDEN"], NY2))

W("<p>Table Y.2. Sums over the circuits.</p>")
W("<table><tr><th>test cases</th><th>tool</th><th>G</th><th>T (s)</th><th>F (s)</th><th>T &minus; F (s)</th>"
  "<th>per mutant (ms)</th></tr>")
for kind in KINDS:
    for i, t in enumerate(TOOLS):
        v = P[(kind, t)]
        first = "<td rowspan='3'><b>%s</b> (%d)</td>" % (kind, len(CT[kind])) if i == 0 else ""
        W("<tr class='%s'>%s<td>%s</td><td>%d</td><td>%.1f</td><td>%.1f</td><td>%.1f</td><td>%.1f</td></tr>"
          % ("top" if i == 0 else "", first, t, v["G"], v["T"], v["F"], v["W"], v["ms"]))
W("</table>")
W('<figure><img src="figures/y2_time.png"><figcaption>Figure Y.2: total time, fixed cost in grey, mutant work in colour; '
  'black marks: total of each of the 3 runs.</figcaption></figure>')

W('<p class="note">The 3 runs of a tool differ by up to %.0f%% in total time; the order qtest &lt; Muskit &lt; QMutPy is the same '
  'in each run and for both analytic and GOLDEN.</p>' % (100 * SPREAD))
# Wilcoxon signed-rank, one-sided, qtest smaller than the other tool, over the 41 circuits (differences of the medians of 3 runs)
from scipy.stats import wilcoxon, rankdata
WX = []
for t in ("Muskit", "QMutPy"):
    for fn in (lambda d: d["T"], lambda d: (d["T"] - d["F"]) / d["G"]):
        diff = [fn(D[("qtest", c)]) - fn(D[(t, c)]) for c in TAGS]
        assert len(diff) == 41 and all(x < 0 for x in diff)                         # qtest faster on each circuit
        rk = rankdata([abs(x) for x in diff])
        r_rb = (sum(rk[i] for i, x in enumerate(diff) if x < 0) - sum(rk[i] for i, x in enumerate(diff) if x > 0)) / sum(rk)
        WX.append((wilcoxon(diff, alternative="less").pvalue, r_rb))
assert all(abs(p_ - 0.5 ** 41) < 1e-18 and r_ == 1.0 for p_, r_ in WX), WX
W('<p class="note">qtest is faster than Muskit and than QMutPy on each of the 41 circuits, in total time and per generated mutant '
  '(Wilcoxon signed-rank, one-sided, p = %.1f &times; 10<sup>-13</sup>, rank-biserial r = %.1f in every comparison). Scores are not tested: the pools '
  'differ, and qtest&#39;s GOLDEN score follows from its filter.</p>' % (WX[0][0] * 1e13, WX[0][1]))

CSS = """
@page { size: A4 portrait; margin: 13mm 13mm; }
body { font-family: 'Segoe UI', Arial, sans-serif; color: #222; font-size: 10pt; }
h2 { font-size: 14pt; margin: 0 0 6px; }
table { border-collapse: collapse; width: 100%; margin: 6px 0 2px; font-size: 8.6pt; }
tr { break-inside: avoid; }
tr.top td { border-top: 2px solid #666; }
th { background: #eee; text-align: left; padding: 3px 5px; border: 1px solid #999; }
td { padding: 2px 5px; border: 1px solid #999; vertical-align: top; }
ul { margin: 2px 0 4px 18px; padding: 0; } ol { margin: 2px 0 4px 18px; padding: 0; } li { margin: 3px 0; }
.q { margin: 4px 0; }
.note { font-size: 8.6pt; color: #444; margin: 2px 0 8px; }
figure { margin: 6px 0 10px; text-align: center; break-inside: avoid; }
figure img { max-width: 95%; }
figcaption { font-size: 8.5pt; font-style: italic; color: #555; text-align: center; }
code { font-size: 8pt; background: #f3f3f3; padding: 0 2px; }
"""
html = '<!doctype html><html><head><meta charset="utf-8"><title>Y.2 Time</title><style>%s</style></head><body>%s</body></html>' % (CSS, "\n".join(H))
hp = os.path.join(HERE, "y2_page.html")
open(hp, "w", encoding="utf-8").write(html)
pdf = os.path.join(HERE, "y2_page.pdf")
_before = os.path.getmtime(pdf) if os.path.exists(pdf) else 0
subprocess.run([r"C:\Program Files\Google\Chrome\Application\chrome.exe", "--headless", "--disable-gpu", "--no-pdf-header-footer",
                "--print-to-pdf=" + pdf, "file:///" + hp.replace("\\", "/").replace(" ", "%20")], check=True, timeout=120)
assert os.path.getmtime(pdf) > _before, "y2_page.pdf not rewritten: close it in the PDF viewer and run again"
for k, v in P.items():
    print(k, {m: (round(x, 1) if isinstance(x, float) else x) for m, x in v.items()})
print("qmutpy inner", QIN, QW, "spread", SPREAD)
print("wrote", pdf)
