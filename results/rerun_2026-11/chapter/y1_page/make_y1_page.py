"""Builds y1_page.pdf: Part B setup and section Y.1 (mutants on MQT Bench, 3 to 5 qubits).
Every number is read from saved files and checked before it is printed:
  qtest   results/rerun_2026-11/partB/b1/qtest/<tag>.rep{1,2,3}.json, runs.jsonl
  Muskit  results/rerun_2026-11/partB/b1/muskit/<tag>.rep{1,2,3}.judge.json, runs.jsonl  (generated in Muskit's env,
          judged by the benchmark test in qtest's env); re-judge of rep 1 with failure type:
          results/rerun_2026-12_qmutpy37/muskit_check/muskit_kills_rep1.csv
  QMutPy  results/rerun_2026-12_qmutpy37/b1/<tag>.rep{1,2,3}.log, runs.jsonl, env_versions.txt (Python 3.7 env, as in Part A);
          re-run of every killed mutant with failure type: results/rerun_2026-12_qmutpy37/kills_b1.csv (classify_kills_B.py)
  test type of each circuit: tests/benchmarks/INDEX.md;  environments: results/rerun_2026-11/x3_time/oracle_cost.jsonl (as X.3)
Counting rules (as X.1): invalid = generated but never judged by the test (Muskit: QASM export error; QMutPy: incompetent,
plus killed mutants that crashed before the test's assertion); score = killed / executed. Counts are from run 1 of 3.
Run: python results/rerun_2026-11/chapter/y1_page/make_y1_page.py   (needs matplotlib and Chrome)"""
import csv, json, os, re, statistics, subprocess
from collections import Counter, defaultdict
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
R = os.path.join(ROOT, "results", "rerun_2026-11")
B1 = os.path.join(R, "partB", "b1")
Q37 = os.path.join(ROOT, "results", "rerun_2026-12_qmutpy37")
FIG = os.path.join(HERE, "figures")
os.makedirs(FIG, exist_ok=True)
TOOLS = ["qtest", "Muskit", "QMutPy"]
TC = {"qtest": "#2b6cb0", "Muskit": "#dd883d", "QMutPy": "#7a68b3"}      # as in the Part A pages
KINDS = ["analytic", "GOLDEN"]
FAMS = "ae bv dj ghz graphstate grover qaoa qft qftentangled qnn qpeexact qpeinexact vqe_real_amp wstate".split()
ALLTAGS = ["mqt_%s_%d" % (f, n) for f in FAMS for n in (3, 4, 5)]
DROP = "mqt_grover_5"
jl = lambda p: [json.loads(l) for l in open(p)]

KIND = {}
for line in open(os.path.join(ROOT, "tests", "benchmarks", "INDEX.md"), encoding="utf-8"):
    m = re.match(r"- `test_(mqt_\w+)\.py`: (.*)", line)
    if m and m.group(1) in ALLTAGS:
        KIND[m.group(1)] = "GOLDEN" if m.group(2).startswith("GOLDEN") else "analytic"
assert set(KIND) == set(ALLTAGS) and len(ALLTAGS) == 42
NK = Counter(KIND.values())
assert NK == {"analytic": 30, "GOLDEN": 12} and KIND[DROP] == "analytic"
GOLDFAM = sorted({t[4:].rsplit("_", 1)[0] for t in ALLTAGS if KIND[t] == "GOLDEN"})
TAGS = [t for t in ALLTAGS if t != DROP]

envtxt = open(os.path.join(Q37, "env_versions.txt"), encoding="utf-8").read()
assert "Python 3.7.9" in envtxt and "qiskit-terra         0.24.2" in envtxt and "power: AC" in envtxt
qrun = defaultdict(dict)
for r in jl(os.path.join(Q37, "b1", "runs.jsonl")):
    qrun[r["tag"]][r["rep"]] = r
assert set(qrun) == set(ALLTAGS)
assert all(qrun[t][k]["status"] == "finished" for t in TAGS for k in (1, 2, 3))
assert qrun[DROP][1]["status"] == "timeout" and qrun[DROP][1]["seconds"] >= 900 and qrun[DROP][2]["status"] == "NOT RUN"


def qsum(tag, rep):
    s = open(os.path.join(Q37, "b1", "%s.rep%d.log" % (tag, rep)), encoding="utf-8", errors="replace").read()
    return {k: int(re.search(r"^   - %s: (\d+)" % k, s, re.M).group(1)) for k in ("all", "killed", "survived", "incompetent", "timeout")}


QS = {t: qsum(t, 1) for t in TAGS}
assert all(qsum(t, k) == QS[t] for t in TAGS for k in (2, 3)), "QMutPy counts differ between runs"
assert all(QS[t]["timeout"] == 0 for t in TAGS)
assert all(QS[t]["all"] == QS[t]["killed"] + QS[t]["survived"] + QS[t]["incompetent"] for t in TAGS)
KB = [r for r in csv.DictReader(open(os.path.join(Q37, "kills_b1.csv"))) if r["circuit"] != DROP]
assert Counter(r["circuit"] for r in KB) == Counter({t: QS[t]["killed"] for t in TAGS if QS[t]["killed"]})   # every kill re-run
assert all(r["outcome"] in ("AssertionError", "CircuitError", "NameError") for r in KB)                    # none passed on re-run
QCR = Counter(r["circuit"] for r in KB if r["outcome"] != "AssertionError")
CRT = Counter((r["outcome"], r["op"]) for r in KB if r["outcome"] != "AssertionError")
assert all(("bit index" in r["detail"]) == (r["outcome"] == "CircuitError") for r in KB if r["outcome"] != "AssertionError")
assert all("ClassicalRegister" in r["detail"] for r in KB if r["outcome"] == "NameError")
assert {o for o, _ in CRT if o == "NameError"} and {op for o, op in CRT if o == "NameError"} == {"QMI"}
assert {op for o, op in CRT if o == "CircuitError"} == {"QGI", "QGR", "QMI"}

trun = defaultdict(dict)
for r in jl(os.path.join(B1, "qtest", "runs.jsonl")):
    trun[r["tag"]][r["rep"]] = r
assert all(trun[t][k]["status"] == "finished" for t in ALLTAGS for k in (1, 2, 3))


def qt(tag, rep):
    d = json.load(open(os.path.join(B1, "qtest", "%s.rep%d.json" % (tag, rep))))
    assert len(d) == 1
    v = list(d.values())[0]
    assert v["total_generated"] == v["filtered_out"] + v["executed"] == v["filtered_out"] + v["executed"]
    assert sum(v["excluded_breakdown"].values()) == v["filtered_out"]
    return dict(gen=v["total_generated"], filt=v["filtered_out"], exe=v["executed"], killed=v["killed"], why=v["excluded_breakdown"])


TS = {t: qt(t, 1) for t in TAGS}
QMAX = max(r["seconds"] for t in ALLTAGS for r in trun[t].values())
assert QMAX < 900                                   # no qtest run came near its 1800 s cap (run_B.py)
assert all(qt(t, k) == TS[t] for t in TAGS for k in (2, 3)), "qtest counts differ between runs"

mrun = defaultdict(dict)
for r in jl(os.path.join(B1, "muskit", "runs.jsonl")):
    mrun[r["tag"]][r["rep"]] = r
assert all(mrun[t][k]["status"] == "finished" for t in ALLTAGS for k in (1, 2, 3))


def mk(tag, rep):
    d = json.load(open(os.path.join(B1, "muskit", "%s.rep%d.judge.json" % (tag, rep))))
    assert d["load_errors"] == 0 and d["fatal"] is None and d["killed"] + d["survived"] == d["generated"]
    return dict(gen=d["generated"] + d["export_errors"], inv=d["export_errors"], exe=d["generated"], killed=d["killed"])


MS = {t: mk(t, 1) for t in TAGS}
MREP = {k: {t: mk(t, k) for t in TAGS} for k in (1, 2, 3)}
assert all(MREP[k][t]["gen"] == MS[t]["gen"] and MREP[k][t]["inv"] == MS[t]["inv"] for t in TAGS for k in (2, 3))
# why Muskit's kills vary: between runs, only the angles of rotation gates differ, drawn from {0, pi/2, pi, 3pi/2}
ANG = {"0", "pi/2", "pi", "3*pi/2"}
MDIFF = 0
for t in TAGS:
    g = [{m["file"]: m["qasm"] for m in json.load(open(os.path.join(B1, "muskit", "%s.rep%d.gen.json" % (t, k))))["mutants"]} for k in (1, 2, 3)]
    assert set(g[0]) == set(g[1]) == set(g[2]), t
    for f in g[0]:
        for k in (1, 2):
            if g[k][f] != g[0][f]:
                MDIFF += 1
                l0, l1 = g[0][f].splitlines(), g[k][f].splitlines()
                assert len(l0) == len(l1)
                for x, y in zip(l0, l1):
                    if x != y:
                        mx, my = re.match(r"(\w+)\((.*)\) (.*)", x), re.match(r"(\w+)\((.*)\) (.*)", y)
                        assert mx and my and mx.group(1) == my.group(1) and mx.group(3) == my.group(3), (t, f, x, y)
                        assert mx.group(2) in ANG and my.group(2) in ANG, (t, f, x, y)
assert MDIFF > 0
MJ = list(csv.reader(open(os.path.join(Q37, "muskit_check", "muskit_kills_rep1.csv"))))
assert {r[2] for r in MJ if r[1] != "__count__"} == {"AssertionError"}           # no Muskit kill is a crash
for r in MJ:
    if r[1] == "__count__":
        a, b = r[2].split()[1], r[2].split()[3]
        assert a == b, r                                                         # re-judging reproduces the saved kills
        if r[0] != DROP:
            assert int(a) == MS[r[0]]["killed"], r

ROWS = {}
WHY = {}
for kind in KINDS:
    tg = [t for t in TAGS if KIND[t] == kind]
    WHY[kind] = {k: sum(TS[t]["why"].get(k, 0) for t in tg) for k in ("input_masked", "duplicate", "equivalent_circuit", "global_phase")}
    assert sum(WHY[kind].values()) == sum(TS[t]["filt"] for t in tg), (kind, WHY[kind])   # no other reason
    q = dict(gen=sum(TS[t]["gen"] for t in tg), filt=sum(TS[t]["filt"] for t in tg), exe=sum(TS[t]["exe"] for t in tg),
             killed=sum(TS[t]["killed"] for t in tg), inc=0, crash=0, inv=0)
    m = dict(gen=sum(MS[t]["gen"] for t in tg), inv=sum(MS[t]["inv"] for t in tg), filt=0, exe=sum(MS[t]["exe"] for t in tg),
             killed=sum(MS[t]["killed"] for t in tg))
    inc, cr = sum(QS[t]["incompetent"] for t in tg), sum(QCR[t] for t in tg)
    p = dict(gen=sum(QS[t]["all"] for t in tg), inc=inc, crash=cr, inv=inc + cr, filt=0,
             killed=sum(QS[t]["killed"] for t in tg) - cr, mutpy_killed=sum(QS[t]["killed"] for t in tg))
    p["exe"] = p["gen"] - p["inv"]
    assert p["exe"] == sum(QS[t]["killed"] + QS[t]["survived"] for t in tg) - cr
    for d in (q, m, p):
        assert d["gen"] == d.get("inv", 0) + d["filt"] + d["exe"] and d["killed"] <= d["exe"]
        d["score"] = 100.0 * d["killed"] / d["exe"]
    p["mutpy_score"] = 100.0 * p["mutpy_killed"] / (p["exe"] + cr)
    m["krange"] = sorted(sum(MREP[k][t]["killed"] for t in tg) for k in (1, 2, 3))
    q["why"] = sum((Counter(TS[t]["why"]) for t in tg), Counter())
    ROWS[kind] = {"qtest": q, "Muskit": m, "QMutPy": p}
    ROWS[kind]["n"] = len(tg)
assert ROWS["analytic"]["n"] == 29 and ROWS["GOLDEN"]["n"] == 12
# known totals of these runs (qtest, Muskit run 1; QMutPy Python 3.7 run)
assert (ROWS["analytic"]["qtest"]["gen"], ROWS["analytic"]["qtest"]["exe"], ROWS["analytic"]["qtest"]["killed"]) == (22919, 18566, 17027)
assert (ROWS["GOLDEN"]["qtest"]["gen"], ROWS["GOLDEN"]["qtest"]["killed"]) == (23955, 21438)
assert (ROWS["analytic"]["Muskit"]["gen"], ROWS["analytic"]["Muskit"]["killed"]) == (12981, 9181)
assert (ROWS["GOLDEN"]["Muskit"]["gen"], ROWS["GOLDEN"]["Muskit"]["inv"], ROWS["GOLDEN"]["Muskit"]["killed"]) == (19138, 40, 16367)
assert (ROWS["analytic"]["QMutPy"]["gen"], ROWS["analytic"]["QMutPy"]["inc"], ROWS["analytic"]["QMutPy"]["crash"]) == (11316, 322, 1424)
assert (ROWS["GOLDEN"]["QMutPy"]["gen"], ROWS["GOLDEN"]["QMutPy"]["inc"], ROWS["GOLDEN"]["QMutPy"]["crash"]) == (13785, 694, 5219)
GRO = TS[DROP] if DROP in TS else qt(DROP, 1)

# survivors per family (where the test is blind): families with survivors, per tool and test type
SURV = {}
for t in TAGS:
    f = t[4:].rsplit("_", 1)[0]
    SURV.setdefault(f, Counter())
    SURV[f]["qtest"] += TS[t]["exe"] - TS[t]["killed"]
    SURV[f]["Muskit"] += MS[t]["exe"] - MS[t]["killed"]
    SURV[f]["QMutPy"] += QS[t]["survived"]
SFAM_Q = [f for f in FAMS if SURV.get(f, {}).get("qtest")]
assert SFAM_Q == ["dj", "grover", "qpeinexact"]
assert all(SURV[f]["qtest"] == 0 for f in FAMS if f not in SFAM_Q)
QSV = {f: SURV[f]["qtest"] for f in SFAM_Q}
QSV_ALL = sum(ROWS["analytic"]["qtest"]["exe"] - ROWS["analytic"]["qtest"]["killed"] for _ in [0])
assert sum(QSV.values()) == QSV_ALL and ROWS["GOLDEN"]["qtest"]["exe"] == ROWS["GOLDEN"]["qtest"]["killed"]

# environments as printed in X.3
OC = {json.loads(l)["tool"]: json.loads(l) for l in open(os.path.join(R, "x3_time", "oracle_cost.jsonl"))}
assert OC["qmutpy37"]["python"] == "3.7.9" and OC["qmutpy37"]["qiskit"] == "0.24.2"
ENV = {"qtest": OC["qtest"], "Muskit": OC["muskit"], "QMutPy": OC["qmutpy37"]}

fig, ax = plt.subplots(figsize=(7.4, 2.5))
y, ys, lab = 0, [], []
SEG = [("killed", "killed", None), ("survived", "survived", None), ("filt", "filtered", "#d9d9d9"), ("inv", "invalid", "#8c8c8c")]
for kind in KINDS:
    for t in TOOLS:
        d = ROWS[kind][t]
        vals = dict(killed=d["killed"], survived=d["exe"] - d["killed"], filt=d["filt"], inv=d["inv"])
        assert sum(vals.values()) == d["gen"]
        left = 0
        for key, name, col in SEG:
            w = 100.0 * vals[key] / d["gen"]
            c = col or (TC[t] if key == "killed" else "white")
            ax.barh(y, w, left=left, color=c, edgecolor=TC[t] if key == "survived" else "none", height=0.7, hatch="////" if key == "survived" else None,
                    linewidth=0.6)
            if w >= 7:
                ax.text(left + w / 2, y, "%.0f%%" % w, ha="center", va="center", fontsize=7, color="white" if key in ("killed", "inv") else "#222",
                        bbox=dict(boxstyle="square,pad=0.15", fc="white", ec="none") if key == "survived" else None)
            left += w
        ax.text(101, y, "%d generated" % d["gen"], va="center", fontsize=7)
        ys.append(y); lab.append("%s, %s" % (kind, t)); y += 1
    y += 0.5
ax.set_yticks(ys); ax.set_yticklabels(lab, fontsize=7.5); ax.invert_yaxis(); ax.set_xlim(0, 122)
ax.set_xticks(range(0, 101, 20)); ax.set_xlabel("% of generated mutants", fontsize=8); ax.tick_params(axis="x", labelsize=7.5)
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color="#555", label="killed (tool colour)"), Patch(facecolor="white", edgecolor="#555", hatch="////", label="survived"),
                   Patch(color="#d9d9d9", label="filtered"), Patch(color="#8c8c8c", label="invalid")],
          fontsize=7, frameon=False, ncol=4, loc="upper center", bbox_to_anchor=(0.45, 1.13))
for sp in ("top", "right"):
    ax.spines[sp].set_visible(False)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "y1_mutants.png"), dpi=200); plt.close(fig)

H = []
W = H.append
W("<h2>Part B: benchmarks</h2>")
W("<ul>")
W("<li>%d MQT Bench circuits (%d families &times; 3, 4, 5 qubits). Same circuit and same test case for all three tools.</li>"
  % (len(ALLTAGS), len(FAMS)))
W("<li><b>Analytic</b> (%d): asserts a property of the algorithm. <b>GOLDEN</b> (%d: %s): output state = state of the "
  "unmutated circuit.</li>" % (NK["analytic"], NK["GOLDEN"], ", ".join(GOLDFAM)))
W("<li>%s left out: QMutPy did not finish it in 900 s. Analytic = %d circuits.</li></ul>" % (DROP, ROWS["analytic"]["n"]))

W("<h2>Y.1 Mutants (MQT Bench, 3 to 5 qubits)</h2>")
W('<p class="q"><b>Question.</b> With the same test case judging every tool&#39;s mutants, how many mutants does each tool '
  'produce, run and kill?</p>')
W("<table><tr><th>test cases</th><th>tool</th><th>generated</th><th>invalid</th><th>filtered</th><th>executed</th>"
  "<th>killed</th><th>score</th></tr>")
for kind in KINDS:
    for i, t in enumerate(TOOLS):
        d = ROWS[kind][t]
        inv = "0 (none reported)" if t == "qtest" else ("%d (%d incompetent + %d crash)" % (d["inv"], d["inc"], d["crash"]) if t == "QMutPy" else "%d" % d["inv"])
        first = "<td rowspan='3'><b>%s</b> (%d)</td>" % (kind, ROWS[kind]["n"]) if i == 0 else ""
        W("<tr class='%s'>%s<td>%s</td><td>%d</td><td>%s</td><td>%d</td><td>%d</td><td>%d</td><td>%.1f%%</td></tr>"
          % ("top" if i == 0 else "", first, t, d["gen"], inv, d["filt"], d["exe"], d["killed"], d["score"]))
W("</table>")
a, g = ROWS["analytic"], ROWS["GOLDEN"]
W('<p class="note">Score = killed / executed. Invalid: never judged by the test. Pools differ, so scores are not a ranking. '
  'Muskit: run 1 of 3 shown; kills vary by up to %d / %d (analytic / GOLDEN).</p>'
  % (a["Muskit"]["krange"][-1] - a["Muskit"]["krange"][0], g["Muskit"]["krange"][-1] - g["Muskit"]["krange"][0]))
_wl = lambda k: "input masked %d, duplicate %d, equivalent %d, global phase %d" % (WHY[k]["input_masked"], WHY[k]["duplicate"], WHY[k]["equivalent_circuit"], WHY[k]["global_phase"])
print("WHY", WHY)
W('<p class="note">qtest filtered: analytic %d (%s); GOLDEN %d (%s).</p>' % (ROWS["analytic"]["qtest"]["filt"], _wl("analytic"), ROWS["GOLDEN"]["qtest"]["filt"], _wl("GOLDEN")))

nm = Counter(o for o, _ in CRT.elements())
assert nm["CircuitError"] + nm["NameError"] == a["QMutPy"]["crash"] + g["QMutPy"]["crash"]
W("<ol>")
W("<li>QMutPy crashes as in X.1 (%d angle used as a qubit, %d missing import); counted as kills, as MutPy does, its scores would be %.1f%% / %.1f%%.</li>"
  % (nm["CircuitError"], nm["NameError"], a["QMutPy"]["mutpy_score"], g["QMutPy"]["mutpy_score"]))
assert [t for t in TAGS if t.startswith("mqt_grover") and TS[t]["exe"] > TS[t]["killed"]] == ["mqt_grover_4"]
assert g["qtest"]["killed"] == g["qtest"]["exe"]
W("<li><b>GOLDEN</b> compares the whole output state, and qtest runs only mutants that change it from |0&hellip;0&gt;, so its 100%% follows from "
  "its filter.</li>" % ())
W("<li><b>qtest</b> survivors are all where the test checks only part of the output: Deutsch-Jozsa (%d; only the data "
  "register), QPE with an inexact phase (%d; only a probability bound), Grover 4 qubits (%d; probabilities, not phases).</li>"
  % (QSV["dj"], QSV["qpeinexact"], QSV["grover"]))
W("</ol>")
W('<figure><img src="figures/y1_mutants.png"><figcaption>Figure Y.1: what happens to the generated mutants, as a share of all generated mutants. The scores in the table are killed out of executed.</figcaption></figure>')

CSS = """
@page { size: A4 portrait; margin: 13mm 13mm; }
body { font-family: 'Segoe UI', Arial, sans-serif; color: #222; font-size: 10pt; }
h2 { font-size: 14pt; margin: 10px 0 6px; } h3 { font-size: 11pt; margin: 4px 0; }
table { border-collapse: collapse; width: 100%; margin: 6px 0 2px; font-size: 8.6pt; }
tr { break-inside: avoid; }
tr.top td { border-top: 2px solid #666; }
th { background: #eee; text-align: left; padding: 3px 5px; border: 1px solid #999; }
td { padding: 2px 5px; border: 1px solid #999; vertical-align: top; }
.note { font-size: 8.2pt; color: #444; margin: 2px 0 8px; }
ul { margin: 2px 0 4px 18px; padding: 0; } ol { margin: 2px 0 4px 18px; padding: 0; } li { margin: 3px 0; }
.q { margin: 4px 0; }
figure { margin: 6px 0 10px; text-align: center; break-inside: avoid; }
figure img { max-width: 92%; }
figcaption { font-size: 8.5pt; font-style: italic; color: #555; text-align: center; }
code { font-size: 8pt; background: #f3f3f3; padding: 0 2px; }
"""
html = '<!doctype html><html><head><meta charset="utf-8"><title>Y.1 Mutants</title><style>%s</style></head><body>%s</body></html>' % (CSS, "\n".join(H))
hp = os.path.join(HERE, "y1_page.html")
open(hp, "w", encoding="utf-8").write(html)
pdf = os.path.join(HERE, "y1_page.pdf")
_before = os.path.getmtime(pdf) if os.path.exists(pdf) else 0
subprocess.run([r"C:\Program Files\Google\Chrome\Application\chrome.exe", "--headless", "--disable-gpu", "--no-pdf-header-footer",
                "--print-to-pdf=" + pdf, "file:///" + hp.replace("\\", "/").replace(" ", "%20")], check=True, timeout=120)
assert os.path.getmtime(pdf) > _before, "y1_page.pdf not rewritten: close it in the PDF viewer and run again"
for kind in KINDS:
    print(kind, {t: {k: (round(v, 1) if isinstance(v, float) else v) for k, v in ROWS[kind][t].items() if k != "why"} for t in TOOLS})
print("qtest survivors", QSV, "crash types", dict(CRT))
print("wrote", pdf)
