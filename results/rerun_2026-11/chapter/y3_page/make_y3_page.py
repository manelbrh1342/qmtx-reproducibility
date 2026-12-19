"""Builds y3_page.pdf: section Y.3 (time as the circuit grows: MQT Bench QFT at 6, 8 and 12 qubits).
Every number is read from saved files and checked before it is printed:
  counts  qtest   results/rerun_2026-11/partB3b/qtest/<tag>.json
          Muskit  results/rerun_2026-11/partB3b/muskit/<tag>.judge.json (generated in Muskit's env, judged by the test in qtest's env)
          QMutPy  results/rerun_2026-12_qmutpy37/b3b/<tag>.rep1.log (Python 3.7 env), kills_b3b.csv (failure type of every kill)
  time    results/rerun_2026-12_ytime/runs/runs.jsonl (same session as Y.2; 3 runs real + 3 with zero mutants; every run
          checked against the counts above; Muskit kills vary between runs, so they are compared as a range)
Counting rules as Y.1; time method as Y.2 (T, F = median of 3; per generated mutant = (T - F) / G).
Run: python results/rerun_2026-11/chapter/y3_page/make_y3_page.py   (needs matplotlib and Chrome)"""
import csv, json, os, re, statistics, subprocess
from collections import Counter, defaultdict
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
B3 = os.path.join(ROOT, "results", "rerun_2026-11", "partB3b")
Q37 = os.path.join(ROOT, "results", "rerun_2026-12_qmutpy37")
YT = os.path.join(ROOT, "results", "rerun_2026-12_ytime", "runs")
FIG = os.path.join(HERE, "figures")
os.makedirs(FIG, exist_ok=True)
TOOLS = ["qtest", "Muskit", "QMutPy"]
KEY = {"qtest": "qtest", "Muskit": "muskit", "QMutPy": "qmutpy37"}
TC = {"qtest": "#2b6cb0", "Muskit": "#dd883d", "QMutPy": "#7a68b3"}
NQ = [6, 8, 12]
TAGS = ["mqt_qft_%d" % n for n in NQ]
med = statistics.median

for line in open(os.path.join(ROOT, "tests", "benchmarks", "INDEX.md"), encoding="utf-8"):
    m = re.match(r"- `test_(mqt_qft_\d+)\.py`: (.*)", line)
    if m and m.group(1) in TAGS:
        assert m.group(2).startswith("QFT of |0..0>: uniform magnitudes"), line

CNT = {}
for t in TAGS:
    v = json.load(open(os.path.join(B3, "qtest", t + ".json")))
    assert len(v) == 1
    v = list(v.values())[0]
    assert v["total_generated"] == v["filtered_out"] + v["executed"]
    CNT[("qtest", t)] = dict(gen=v["total_generated"], inv=0, filt=v["filtered_out"], exe=v["executed"], killed=v["killed"])
    m = json.load(open(os.path.join(B3, "muskit", t + ".judge.json")))
    assert m["load_errors"] == 0 and m["fatal"] is None and m["killed"] + m["survived"] == m["generated"]
    CNT[("Muskit", t)] = dict(gen=m["generated"] + m["export_errors"], inv=m["export_errors"], filt=0, exe=m["generated"], killed=m["killed"])
    s = open(os.path.join(Q37, "b3b", t + ".rep1.log"), encoding="utf-8", errors="replace").read()
    q = {k: int(re.search(r"^   - %s: (\d+)" % k, s, re.M).group(1)) for k in ("all", "killed", "survived", "incompetent", "timeout")}
    assert q["timeout"] == 0 and q["all"] == q["killed"] + q["survived"] + q["incompetent"]
    CNT[("QMutPy", t)] = q
KB = list(csv.DictReader(open(os.path.join(Q37, "kills_b3b.csv"))))
assert Counter(r["circuit"] for r in KB) == Counter({t: CNT[("QMutPy", t)]["killed"] for t in TAGS})   # every kill re-run
assert all(r["outcome"] in ("AssertionError", "CircuitError", "NameError") for r in KB)                # none passed on re-run
CR = Counter(r["circuit"] for r in KB if r["outcome"] != "AssertionError")
for t in TAGS:
    q = CNT[("QMutPy", t)]
    CNT[("QMutPy", t)] = dict(gen=q["all"], inc=q["incompetent"], crash=CR[t], inv=q["incompetent"] + CR[t], filt=0,
                              exe=q["all"] - q["incompetent"] - CR[t], killed=q["killed"] - CR[t])
for d in CNT.values():
    assert d["gen"] == d["inv"] + d["filt"] + d["exe"] and d["killed"] <= d["exe"]
# known values (as in the B3b report; QMutPy from the Python 3.7 run)
assert [CNT[("qtest", t)]["gen"] for t in TAGS] == [2031, 4908, 18714]
assert [CNT[("Muskit", t)]["gen"] for t in TAGS] == [372, 496, 744]
assert [CNT[("QMutPy", t)]["gen"] for t in TAGS] == [564, 936, 1956]

ENV = [json.loads(l) for l in open(os.path.join(YT, "env.json"))]
assert all(e["battery"] == "2" for e in ENV) and len({(e["power_plan"], e["cpu"], e["when"][:10]) for e in ENV}) == 1
C = defaultdict(list)
for r in map(json.loads, open(os.path.join(YT, "runs.jsonl"))):
    if r["circuit"] in TAGS:
        assert r["ok"] and r["rc"] == 0 and r["battery"] == "2"
        C[(r["tool"], r["circuit"], r["mode"])].append(r)
assert len(C) == 3 * 3 * 2 and all(sorted(x["rep"] for x in v) == [1, 2, 3] for v in C.values())
MK = {}
for t in TAGS:
    for x in C[("qtest", t, "real")]:
        c = CNT[("qtest", t)]
        assert x["counts"] == dict(generated=c["gen"], filtered=c["filt"], executed=c["exe"], killed=c["killed"])
    for x in C[("qmutpy37", t, "real")]:
        c = CNT[("QMutPy", t)]
        assert (x["counts"]["generated"], x["counts"]["incompetent"], x["counts"]["killed"]) == (c["gen"], c["inc"], c["killed"] + c["crash"])
    for x in C[("muskit", t, "real")]:
        assert x["counts"]["generated"] == CNT[("Muskit", t)]["exe"]
    MK[t] = sorted([CNT[("Muskit", t)]["killed"]] + [x["counts"]["killed"] for x in C[("muskit", t, "real")]])
    assert all(x["counts"]["generated"] == 0 for k in KEY.values() for x in C[(k, t, "null")])
NRUN = sum(len(v) for v in C.values())
TM = {}
for tool in TOOLS:
    for t in TAGS:
        T = med(x["seconds"] for x in C[(KEY[tool], t, "real")])
        F = med(x["seconds"] for x in C[(KEY[tool], t, "null")])
        g, e = CNT[(tool, t)]["gen"], CNT[(tool, t)]["exe"]
        TM[(tool, t)] = dict(T=T, F=F, W=T - F, ms=1000.0 * (T - F) / g, mse=1000.0 * (T - F) / e)
assert max(x["seconds"] for v in C.values() for x in v) < 900

a, b = TAGS[0], TAGS[-1]
GROW = {tool: CNT[(tool, b)]["gen"] / CNT[(tool, a)]["gen"] for tool in TOOLS}
assert GROW["qtest"] > GROW["QMutPy"] > GROW["Muskit"]
# at 12 qubits qtest is slower in total than Muskit, faster than QMutPy; per mutant it is the fastest at every size
assert TM[("Muskit", b)]["T"] < TM[("qtest", b)]["T"] < TM[("QMutPy", b)]["T"]
assert all(TM[("qtest", t)]["T"] < TM[("Muskit", t)]["T"] for t in TAGS[:1])
assert all(TM[("qtest", t)]["ms"] < min(TM[(x, t)]["ms"] for x in ("Muskit", "QMutPy")) for t in TAGS)
# per executed mutant (qtest skips the test on the filtered ones) it is still the fastest
assert all(TM[("qtest", t)]["mse"] < min(TM[(x, t)]["mse"] for x in ("Muskit", "QMutPy")) for t in TAGS)
# total-time order of qtest vs Muskit, per size (printed)
QM_ORDER = {t: TM[("qtest", t)]["T"] - TM[("Muskit", t)]["T"] for t in TAGS}
assert QM_ORDER[TAGS[0]] < -1 and abs(QM_ORDER[TAGS[1]]) < 0.5 and QM_ORDER[TAGS[2]] > 1     # faster / equal / slower
FILT = {t: 100.0 * CNT[("qtest", t)]["filt"] / CNT[("qtest", t)]["gen"] for t in TAGS}

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.4, 2.5))
for tool in TOOLS:
    ax1.plot(NQ, [TM[(tool, t)]["T"] for t in TAGS], "o-", color=TC[tool], label=tool, lw=1.5, ms=4)
    ax1.annotate("%d mutants" % CNT[(tool, b)]["gen"], (12, TM[(tool, b)]["T"]), textcoords="offset points", xytext=(5, -3),
                 fontsize=7, color=TC[tool])
    ax2.plot(NQ, [TM[(tool, t)]["ms"] for t in TAGS], "o-", color=TC[tool], lw=1.5, ms=4)
ax1.set_title("total time T (s)", fontsize=8, loc="left")
ax2.set_title("per generated mutant (ms)", fontsize=8, loc="left")
for ax in (ax1, ax2):
    ax.set_xticks(NQ); ax.set_xlabel("qubits", fontsize=8); ax.tick_params(labelsize=7.5); ax.set_ylim(bottom=0)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
ax1.set_xlim(5.5, 15.2)
ax1.legend(fontsize=7, frameon=False, loc="upper left")
fig.tight_layout()
fig.savefig(os.path.join(FIG, "y3_time.png"), dpi=200); plt.close(fig)

H = []
W = H.append
W("<h2>Y.3 Time as the circuit grows (QFT, 6, 8 and 12 qubits)</h2>")
W('<p class="q"><b>Question.</b> How do the three tools behave on the same circuit as it grows?</p>')
W("<ul><li><b>Circuit:</b> MQT Bench QFT at 6, 8 and 12 qubits.</li>"
  "<li><b>Test case</b> (one per size, judges the mutants of all three tools): input |0&hellip;0&gt;; the test asserts that "
  "all 2<sup>n</sup> output amplitudes have magnitude 1/&radic;2<sup>n</sup> and the same phase.</li>"
  "</ul>")
W("<table><tr><th>circuit</th><th>tool</th><th>generated</th><th>invalid</th><th>filtered</th><th>executed</th>"
  "<th>killed</th><th>T (s)</th><th>F (s)</th><th>per mutant (ms)</th></tr>")
for n, t in zip(NQ, TAGS):
    for i, tool in enumerate(TOOLS):
        d, x = CNT[(tool, t)], TM[(tool, t)]
        inv = "0 (none reported)" if tool == "qtest" else ("%d (%d incomp. + %d crash)" % (d["inv"], d["inc"], d["crash"]) if tool == "QMutPy" else "%d" % d["inv"])
        first = "<td rowspan='3'><b>%d qubits</b></td>" % n if i == 0 else ""
        W("<tr class='%s'>%s<td>%s</td><td>%d</td><td>%s</td><td>%d</td><td>%d</td><td>%s</td><td>%.1f</td><td>%.1f</td><td>%.1f</td></tr>"
          % ("top" if i == 0 else "", first, tool, d["gen"], inv, d["filt"], d["exe"],
             ("%d&ndash;%d" % (MK[t][0], MK[t][-1])) if tool == "Muskit" else "%d" % d["killed"], x["T"], x["F"], x["ms"]))
W("</table>")
W('<p class="note">QMutPy crash: as Y.1 (fails before the test&#39;s assertion; MutPy counts it as killed). Muskit killed: range '
  'over 4 runs, the result run and the 3 timed runs (random rotation angles, Setup).</p>')
W('<figure><img src="figures/y3_time.png"><figcaption>Figure Y.3: total time (left) and time per generated mutant (right) '
  'as the QFT grows.</figcaption></figure>')
_qm = " / ".join("%.1f" % TM[("qtest", t)]["mse"] for t in TAGS); _mm = " / ".join("%.1f" % TM[("Muskit", t)]["mse"] for t in TAGS)
assert (_qm, _mm) == ("2.5 / 3.9 / 5.5", "17.1 / 18.9 / 26.2"), (_qm, _mm)
# growth from 6 to 12 qubits, from the figures shown in the table (T rounded to 0.1 s)
_g = lambda tool, k: (CNT[(tool, TAGS[2])]["gen"] / CNT[(tool, TAGS[0])]["gen"], round(TM[(tool, TAGS[2])]["T"], 1) / round(TM[(tool, TAGS[0])]["T"], 1))
GR = {t: _g(t, 0) for t in ("qtest", "Muskit", "QMutPy")}
assert [(round(GR[t][0], 1), round(GR[t][1], 1)) for t in ("qtest", "Muskit", "QMutPy")] == [(9.2, 12.5), (2.0, 2.4), (3.5, 9.3)], GR
assert [CNT[("qtest", t)]["gen"] for t in (TAGS[0], TAGS[2])] == [2031, 18714] and [CNT[("Muskit", t)]["gen"] for t in (TAGS[0], TAGS[2])] == [372, 744]
assert [CNT[("QMutPy", t)]["gen"] for t in (TAGS[0], TAGS[2])] == [564, 1956]
assert [round(TM[("QMutPy", t)]["T"], 1) for t in (TAGS[0], TAGS[2])] == [13.0, 121.5] and round(TM[("qtest", TAGS[2])]["ms"], 1) == 2.7
assert [round(TM[("qtest", TAGS[2])]["T"], 1), round(TM[("Muskit", TAGS[2])]["T"], 1)] == [52.3, 21.7] and CNT[("qtest", TAGS[2])]["gen"] // CNT[("Muskit", TAGS[2])]["gen"] == 25
W("<p>Per mutant = (T &minus; F) / generated, as in X.3 (median of 3 runs). Counting only executed mutants, qtest is still the cheapest: "
  "%s ms against %s ms for Muskit (6 / 8 / 12 qubits). Its total cost grows faster, because it inserts every gate of its set at every "
  "position: from 6 to 12 qubits its mutants grow 9.2 times and its total time 12.5 times, against 2.0 and 2.4 times for Muskit and "
  "3.5 and 9.3 times for QMutPy. At 12 qubits it is slower than Muskit in total (52.3 s against 21.7 s, with 25 times more mutants) "
  "but still faster than QMutPy (121.5 s).</p>" % (_qm, _mm))
assert all(TM[("Muskit", t)]["mse"] < TM[("QMutPy", t)]["mse"] for t in TAGS)   # Muskit is the next fastest per executed mutant
assert all(TM[("QMutPy", t)]["T"] > max(TM[(x, t)]["T"] for x in ("qtest", "Muskit")) for t in TAGS)

CSS = """
@page { size: A4 portrait; margin: 13mm 13mm; }
body { font-family: 'Segoe UI', Arial, sans-serif; color: #222; font-size: 10pt; }
h2 { font-size: 14pt; margin: 0 0 6px; }
table { border-collapse: collapse; width: 100%; margin: 6px 0 2px; font-size: 8.4pt; }
tr { break-inside: avoid; }
tr.top td { border-top: 2px solid #666; }
th { background: #eee; text-align: left; padding: 3px 5px; border: 1px solid #999; }
td { padding: 2px 5px; border: 1px solid #999; vertical-align: top; white-space: nowrap; }
.note { font-size: 8.2pt; color: #444; margin: 2px 0 8px; }
ul { margin: 2px 0 4px 18px; padding: 0; } ol { margin: 2px 0 4px 18px; padding: 0; } li { margin: 3px 0; }
.q { margin: 4px 0; }
.note2 { margin: 4px 0; }
figure { margin: 6px 0 10px; text-align: center; break-inside: avoid; }
figure img { max-width: 95%; }
figcaption { font-size: 8.5pt; font-style: italic; color: #555; text-align: center; }
"""
html = '<!doctype html><html><head><meta charset="utf-8"><title>Y.3 Time with width</title><style>%s</style></head><body>%s</body></html>' % (CSS, "\n".join(H))
hp = os.path.join(HERE, "y3_page.html")
open(hp, "w", encoding="utf-8").write(html)
pdf = os.path.join(HERE, "y3_page.pdf")
_before = os.path.getmtime(pdf) if os.path.exists(pdf) else 0
subprocess.run([r"C:\Program Files\Google\Chrome\Application\chrome.exe", "--headless", "--disable-gpu", "--no-pdf-header-footer",
                "--print-to-pdf=" + pdf, "file:///" + hp.replace("\\", "/").replace(" ", "%20")], check=True, timeout=120)
assert os.path.getmtime(pdf) > _before, "y3_page.pdf not rewritten: close it in the PDF viewer and run again"
for k, v in CNT.items():
    print(k, v, {m: round(x, 1) for m, x in TM[k].items()})
print("grow", GROW, "muskit kills", MK, "qtest<muskit total", QM_ORDER)
print("wrote", pdf)
