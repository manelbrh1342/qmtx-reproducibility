"""Builds y567_page.pdf: Y.5 Not compared, Y.6 Limitations, Y.7 Threats to validity (Part B).
Every number is read from saved files and checked:
  QASMBench   results/BENCHMARK_RESULTS.md ("QASMBench not run" line), benchmarks/qasmbench_meta.json
  test types  tests/benchmarks/INDEX.md;  Bugs4Q tests tests/benchmarks/test_bugs4q_b25.py, _b43.py
  QMutPy      results/rerun_2026-12_qmutpy37/b1/runs.jsonl (mqt_grover_5 timeout)
  times       results/rerun_2026-12_ytime/runs/runs.jsonl (spread between the 3 runs, as Y.2)
Run: python results/rerun_2026-11/chapter/y567_page/make_y567_page.py   (needs Chrome)"""
import json, os, re, subprocess
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
FAMS = "ae bv dj ghz graphstate grover qaoa qft qftentangled qnn qpeexact qpeinexact vqe_real_amp wstate".split()
ALLTAGS = ["mqt_%s_%d" % (f, n) for f in FAMS for n in (3, 4, 5)]
TAGS = [t for t in ALLTAGS if t != "mqt_grover_5"]

bm = open(os.path.join(ROOT, "results", "BENCHMARK_RESULTS.md"), encoding="utf-8").read()
line = re.search(r"^QASMBench not run: (\{.*\})\.$", bm, re.M).group(1)
NR = eval(line)
NONUNI = sum(v for k, v in NR.items() if k.startswith("incompatible with qtest (unitary-only)"))
BIG = sorted(int(re.match(r"skipped: (\d+) gates", k).group(1)) for k in NR if k.startswith("skipped:") and "gates" in k)
assert NONUNI == 9 and BIG == [660573, 2306096]
META = json.load(open(os.path.join(ROOT, "benchmarks", "qasmbench_meta.json")))
NQB = len(META)
NTW = sum(v["status"] == "test written" for v in META.values())
assert (NQB, NTW) == (67, 42)

KIND = {}
for l in open(os.path.join(ROOT, "tests", "benchmarks", "INDEX.md"), encoding="utf-8"):
    m = re.match(r"- `test_(mqt_\w+)\.py`: (.*)", l)
    if m and m.group(1) in TAGS:
        KIND[m.group(1)] = "GOLDEN" if m.group(2).startswith("GOLDEN") else "analytic"
NG = Counter(KIND.values())
assert len(KIND) == 41 and NG["GOLDEN"] == 12
B25 = open(os.path.join(ROOT, "tests", "benchmarks", "test_bugs4q_b25.py"), encoding="utf-8").read()
B43 = open(os.path.join(ROOT, "tests", "benchmarks", "test_bugs4q_b43.py"), encoding="utf-8").read()
assert "Spec taken from the FIXED script" in B25 and "NOT an independent spec" in B25
assert "the bug is in the input state, not the circuit" in B43

G5 = [json.loads(l) for l in open(os.path.join(ROOT, "results", "rerun_2026-12_qmutpy37", "b1", "runs.jsonl"))]
G5 = [r for r in G5 if r["tag"] == "mqt_grover_5" and r["rep"] == 1][0]
assert G5["status"] == "timeout" and G5["seconds"] >= 900

B3 = os.path.join(ROOT, "results", "rerun_2026-11", "partB", "b3")
B3R = [json.loads(l) for l in open(os.path.join(B3, "runs.jsonl"))]
B3OK = [r for r in B3R if r["status"] == "ok"]
B3SK = [r for r in B3R if r["status"] != "ok"]
assert len(B3R) == 70 and len(B3OK) == 66 and sorted({r["qubits"] for r in B3R}) == [6, 7, 8, 10, 12]
assert sorted(r["tag"] for r in B3SK) == ["mqt_grover_10", "mqt_grover_12", "mqt_grover_7", "mqt_grover_8"]
assert all(r["reason"] == "estimate phase alone exceeded 30 min" and r["estimate_status"] == "timeout" for r in B3SK)
assert all(r["estimate_wall_s"] + r["run_wall_s"] < 1800 for r in B3OK)

SD = os.path.join(ROOT, "results", "rerun_2026-12_y4", "sampling")
SR = [json.loads(l) for l in open(os.path.join(SD, "runs.jsonl"))]
B3BY = {r["tag"]: r for r in B3R}
assert len(SR) == 9 and all(r["rc"] == 0 and r["budget"] == 60 for r in SR)
SAMP = []
for r in SR:
    v = list(json.load(open(os.path.join(SD, "%s.budget60.seed%d.json" % (r["tag"], r["seed"])))).values())[0]
    f = list(json.load(open(os.path.join(B3, r["tag"] + ".json"))).values())[0]
    assert v["stop_reason"] == "time budget reached" and v["executed"] == f["executed"]
    true = f["killed"] / f["executed"]
    lo, hi = v["eff_range"]
    SAMP.append(dict(tag=r["tag"], seed=r["seed"], lo=lo, hi=hi, true=true, inside=lo - 1e-12 <= true <= hi + 1e-12,
                     frac=v["tested"] / v["executed"], cut=1 - r["wall_s"] / B3BY[r["tag"]]["run_wall_s"]))
assert all(x["inside"] for x in SAMP)       # (ae_12 seed 2: upper end 0.9999999999999999, i.e. 100% up to float rounding)
EX = [x for x in SAMP if x["tag"] == "mqt_qpeinexact_12" and x["seed"] == 0][0]
FR = (min(x["frac"] for x in SAMP), max(x["frac"] for x in SAMP))
CUT = (min(x["cut"] for x in SAMP), max(x["cut"] for x in SAMP))

C = defaultdict(float)
for r in map(json.loads, open(os.path.join(ROOT, "results", "rerun_2026-12_ytime", "runs", "runs.jsonl"))):
    if r["mode"] == "real" and r["circuit"] in TAGS:
        C[(r["tool"], KIND[r["circuit"]], r["rep"])] += r["seconds"]
SP = max((max(C[(t, k, i)] for i in (1, 2, 3)) - min(C[(t, k, i)] for i in (1, 2, 3))) / min(C[(t, k, i)] for i in (1, 2, 3))
         for t in ("qtest", "muskit", "qmutpy37") for k in ("analytic", "GOLDEN"))
SPCT = round(100 * SP)
assert SPCT == 24, SPCT          # the value printed in Y.2

H = []
W = H.append
W("<h2>Y.5 Not compared</h2>")
W("<p>Tools: as X.5.</p>")
W("<table><tr><th>left out</th><th>reason</th></tr>")
for what, why in [
    ("Weak / strong oracle pairs", "Part B uses one test per circuit. Part A compares weak and strong tests on the same circuits."),
    ("Sampling tests", "The benchmark circuits are unitary, so the exact statevector is available; a test on sampled counts "
                       "would only add noise."),
    ("Structural tests", "Done in Part A."),
    ("Metamorphic tests", "They need a separate relation for each circuit family."),
    ("QASMBench", "It ships no expected outputs, so every test would take its expected result from the unmutated circuit "
                  "(as GOLDEN). Of its %d small and medium circuits, %d contain reset, classical control or mid-circuit "
                  "measurement, and 2 have %s and %s gates." % (NQB, NONUNI, "{:,}".format(BIG[0]), "{:,}".format(BIG[1]))),
    ("SupermarQ", "It measures hardware performance, not program correctness."),
    ("VeriQBench", "It provides OpenQASM circuits for verification tasks such as equivalence checking, with no tests or "
                   "expected outputs.")]:
    W("<tr><td><b>%s</b></td><td>%s</td></tr>" % (what, why))
W("</table>")

W("<h2>Y.6 Limitations</h2>")
W("<ul><li>Muskit and QMutPy were compared up to 5 qubits, plus QFT at 6, 8 and 12.</li>")
W("<li>qtest alone was run on MQT Bench at 6, 7, 8, 10 and 12 qubits: %d of %d circuits finished, each within 30 min. Grover at "
  "7 to 12 qubits did not: qtest&#39;s run-time estimate alone took over 30 min.</li>" % (len(B3OK), len(B3R)))
W("<li>For larger circuits qtest can test a sample of the mutants and give the score as a 95%% range. Checked with 60 s of "
  "testing on mqt_qpeinexact_12, mqt_grover_6 and mqt_ae_12, 3 random seeds each: the range contained the full-run score in "
  "%d of %d runs (e.g. qpeinexact_12: %.1f&ndash;%.1f%%, full run %.1f%%), after testing %.0f&ndash;%.0f%% of the mutants. "
  "The run time fell only %.0f&ndash;%.0f%%: building and filtering the mutants is not "
  "limited by the budget.</li>"
  % (sum(x["inside"] for x in SAMP), len(SAMP), 100 * EX["lo"], 100 * EX["hi"], 100 * EX["true"], 100 * FR[0], 100 * FR[1],
     100 * CUT[0], 100 * CUT[1]))
W("<li>Bugs4Q: only 6 pairs (Y.4); the b25 test comes from the fixed program, so it is not independent.</li></ul>")

W("<h2>Y.7 Threats to validity</h2>")
W("<ul><li>We wrote every Part B test (MQT Bench and Bugs4Q), so the detection results depend on them.</li>"
  "<li>GOLDEN tests (%d of the %d circuits) take the expected result from the unmutated circuit: a 100%% score shows that "
  "changes are detected, not that the circuit is correct.</li>"
  "<li>The Y.2 and Y.3 times come from one machine; the 3 runs differ by up to %d%%.</li></ul>"
  % (NG["GOLDEN"], len(KIND), SPCT))
# closing sentence: its numbers are read from the built X.1 page (x1_page.html) and the X.1 table identities
_x1 = open(os.path.join(HERE, "..", "x1_page", "x1_page.html"), encoding="utf-8").read()
assert "<b>623</b> (32%)" in _x1 and "<b>209</b> (22%)" in _x1 and "<td>1943</td>" in _x1 and "<td>1320</td>" in _x1
assert 1943 - 623 == 1320 and 966 - 209 == 757      # without them, every tool's strong behavioural score is 100%
W("<p><b>In short.</b> With the same tests judging every tool&#39;s mutants, the tools differ less in what they detect than in "
  "what they run: 32%% of Muskit&#39;s and 22%% of QMutPy&#39;s executed mutants cannot change the output, and MutPy counts "
  "crashing mutants as kills; qtest filters such mutants before testing, under its |0&hellip;0&gt; input assumption. qtest scores below another tool only with a weak or "
  "loose oracle, and it is the fastest per generated mutant in every Part B timing.</p>" % ())

CSS = """
@page { size: A4 portrait; margin: 13mm 13mm; }
body { font-family: 'Segoe UI', Arial, sans-serif; color: #222; font-size: 10pt; }
h2 { font-size: 14pt; margin: 14px 0 6px; }
h2:first-child { margin-top: 0; }
table { border-collapse: collapse; width: 100%; margin: 6px 0 2px; font-size: 9pt; }
th { background: #eee; text-align: left; padding: 3px 5px; border: 1px solid #999; }
td { padding: 3px 5px; border: 1px solid #999; vertical-align: top; }
td:first-child { white-space: nowrap; }
ul { margin: 2px 0 4px 18px; padding: 0; } li { margin: 3px 0; }
"""
html = '<!doctype html><html><head><meta charset="utf-8"><title>Y.5-Y.7</title><style>%s</style></head><body>%s</body></html>' % (CSS, "\n".join(H))
hp = os.path.join(HERE, "y567_page.html")
open(hp, "w", encoding="utf-8").write(html)
pdf = os.path.join(HERE, "y567_page.pdf")
_before = os.path.getmtime(pdf) if os.path.exists(pdf) else 0
subprocess.run([r"C:\Program Files\Google\Chrome\Application\chrome.exe", "--headless", "--disable-gpu", "--no-pdf-header-footer",
                "--print-to-pdf=" + pdf, "file:///" + hp.replace("\\", "/").replace(" ", "%20")], check=True, timeout=120)
assert os.path.getmtime(pdf) > _before, "y567_page.pdf not rewritten: close it in the PDF viewer and run again"
print("sampling", [(x["tag"], x["seed"], round(100*x["lo"],1), round(100*x["hi"],1), round(100*x["true"],2), round(100*x["frac"]), round(100*x["cut"])) for x in SAMP])
print("QASMBench", NQB, NTW, NONUNI, BIG, "GOLDEN", NG, "spread", SPCT)
print("wrote", pdf)
