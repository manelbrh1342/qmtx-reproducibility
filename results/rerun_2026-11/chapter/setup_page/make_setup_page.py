"""Builds setup_page.pdf: the setup shared by Part A and Part B (tools, how each runs the test, environments, exact simulation,
run-to-run variation, machine). Placed before X.1. Every statement is checked against the code or the saved run files:
  bench/common.py, bench/run_muskit_bench.py      - the shared test (Statevector, no shots); Muskit executor never called
  Muskit/functionalities.py                       - random angle in add() and replace()
  mutpy/operators/qgates.py (qmutpy37 env)        - inserted gate = first item of a Python set
  site-packages dist-info of each env              - versions
  x3_time/oracle_cost.jsonl                       - Python and Qiskit version seen inside each env
  x3_time/*/env.json, rerun_2026-12_ytime/runs/env.json - CPU, power plan, AC power
Run: python results/rerun_2026-11/chapter/setup_page/make_setup_page.py   (needs Chrome)"""
import glob, json, os, re, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
R = os.path.join(ROOT, "results", "rerun_2026-11")
SP = {t: os.path.join(ROOT, "envs", t, "Lib", "site-packages") for t in ("qtest", "muskit", "qmutpy37")}
rd = lambda *p: open(os.path.join(*p), encoding="utf-8").read()


def dist(tool, pkg):
    v = [d[len(pkg) + 1:-len(".dist-info")] for d in os.listdir(SP[tool]) if re.fullmatch(re.escape(pkg) + r"-[\d.]+\.dist-info", d)]
    assert len(v) == 1, (tool, pkg, v)
    return v[0]


# versions: installed packages, and what each env reported when running the test (oracle_cost.jsonl)
OC = {json.loads(l)["tool"]: json.loads(l) for l in open(os.path.join(R, "x3_time", "oracle_cost.jsonl"))}
V = dict(qtest=("qtest", OC["qtest"]["python"], "Qiskit " + dist("qtest", "qiskit")),
         muskit=("muskit", OC["muskit"]["python"], "qiskit-terra " + dist("muskit", "qiskit_terra")),
         qmutpy=("qmutpy37", OC["qmutpy37"]["python"], "qiskit-terra " + dist("qmutpy37", "qiskit_terra")))
assert OC["qtest"]["qiskit"] == dist("qtest", "qiskit") and OC["muskit"]["qiskit"] == dist("muskit", "qiskit_terra")
assert OC["qmutpy37"]["qiskit"] == dist("qmutpy37", "qiskit_terra") and not any(
    d.startswith("qiskit-") for d in os.listdir(SP["qmutpy37"]))
MUTPY = dist("qmutpy37", "MutPy")
assert (MUTPY, OC["qmutpy37"]["python"][:3]) == ("0.6.1", "3.7")
# "last release for Python 3.7": pip run in the Python 3.7 env lists the installable versions, newest first
_avail = re.search(r"Available versions: ([\d.]+),", rd(HERE, "inputs", "pip_index_qiskit_terra_py37.txt")).group(1)
assert _avail == dist("qmutpy37", "qiskit_terra"), _avail

# exact simulation: the shared test never samples; no harness calls Muskit's shot-based executor
common = rd(ROOT, "bench", "common.py")
assert "shots" not in common and "Statevector(qc)" in common and "Operator(qc)" in common
harness = [os.path.join(ROOT, "bench", "run_muskit_bench.py")] + glob.glob(os.path.join(R, "partB", "scripts", "muskit_*.py")) \
    + glob.glob(os.path.join(ROOT, "results", "rerun_2026-12_ytime", "scripts", "*muskit*.py"))
assert len(harness) >= 5
for h in harness:
    s = rd(h)
    assert "executeMutants" not in s and "shots" not in s.lower(), h
bench_tests = glob.glob(os.path.join(ROOT, "tests", "benchmarks", "*.py"))
assert bench_tests and not any(re.search(r"shots|sampler|AerSimulator", rd(f)) for f in bench_tests)
# Part A structural and Part B: Muskit generates in its env, the mutants are judged in qtest's env
assert "(qtest env)" in rd(R, "partB", "scripts", "muskit_judge.py")
assert "muskit_judge_x3.py" in rd(R, "x3_time", "run_x3_time_ops.py") and 'PY["qtest"]' in rd(R, "x3_time", "run_x3_time_ops.py")

# run-to-run variation
mf = rd(SP["muskit"], "Muskit", "functionalities.py")
PH = re.search(r"phases=\[([^\]]*)\]", rd(ROOT, "bench", "run_muskit_bench.py")).group(1)
assert [round(float(x), 6) for x in PH.split(",")] == [0.0, 1.570796, 3.141593, 4.712389]
add_src, rep_src = mf[mf.index("def add("):mf.index("def replace(")], mf[mf.index("def replace("):mf.index("def remove(")]
assert "random.randint" in add_src and "random.randint" in rep_src
qg = rd(SP["qmutpy37"], "mutpy", "operators", "qgates.py")
assert "random" not in qg and "gate_to_gate = { g: set()" in qg and "new_gate = gates_list[0]" in qg

# machine: every timing session on the same CPU, high-performance plan, AC power (battery status 2)
envs = glob.glob(os.path.join(R, "x3_time", "*", "env.json")) + [os.path.join(ROOT, "results", "rerun_2026-12_ytime", "runs", "env.json")]
envs = [e for e in envs if "on_battery" not in e]
rows = [json.loads(l) for e in envs for l in open(e)]
assert len(rows) >= 5
CPU = rows[0]["cpu"]
assert all(r["cpu"] == CPU and r["battery"] == "2" and "High performance" in r["power_plan"] for r in rows)

H = []
W = H.append
W("<h2>Setup</h2>")
W("<p>The same circuits and the same test code judge the mutants of all three tools. Each tool runs that test its own way:</p>")
W("<table><tr><th>tool</th><th>how it makes mutants and runs the test</th><th>environment</th></tr>")
W("<tr><td>qtest</td><td>pytest plugin: builds the mutants from the circuit object, filters out the mutants that cannot change the output, then re-runs the "
  "marked test on each mutant.</td><td>Python %s, %s</td></tr>" % V["qtest"][1:])
W("<tr><td>Muskit</td><td>generator only: writes one source file per mutant; our script loads each file and runs the test on it. "
  "In Part A structural tests and in all of Part B, the mutants are exported and judged in qtest&#39;s environment."
  "</td><td>Python %s, %s</td></tr>" % V["muskit"][1:])
W("<tr><td>QMutPy</td><td>MutPy %s: mutates the Python source and runs the test as a unittest. MutPy supports Python up to 3.7, "
  "and qiskit-terra %s is the last release for Python 3.7.</td><td>Python %s, %s</td></tr>"
  % (MUTPY, V["qmutpy"][2].split()[-1], V["qmutpy"][1], V["qmutpy"][2]))
W("</table>")
W("<ul>")
W("<li><b>Exact simulation.</b> Every test computes the exact final state or matrix (no shots, no noise). Muskit&#39;s own "
  "shot-based executor is not used.</li>")
W("<li><b>Test input.</b> qtest runs circuits from |0&hellip;0&rang; only. Before a behavioural test, it drops mutants whose "
  "output from |0&hellip;0&rang; is unchanged (up to global phase). Those that still differ for other inputs are called "
  "<i>input masked</i>: they may be faults for other inputs, but no test from |0&hellip;0&rang; can detect them. Before an operator test, which checks every input, "
  "these mutants are kept, but mutants with exactly the original matrix are removed. Before a structural test, which checks the gate list, "
  "only duplicates are removed. The same criterion counts Muskit&#39;s and QMutPy&#39;s executed mutants that "
  "cannot change the output.</li>")
W("<li><b>Weak and strong oracles.</b> For each circuit we wrote a strong oracle, which checks the whole output (state or matrix), and a "
  "weak oracle, which checks only part of it, such as one probability or a bound. Weak oracles stand for the partial checks developers "
  "often write; they show how well each tool&#39;s mutants expose a test that checks too little.</li>")
W("<li><b>Run-to-run variation.</b> qtest gives the same mutants in every run. Muskit draws the angle of each rotation it adds or "
  "substitutes from 0, &pi;/2, &pi;, 3&pi;/2 at random. The gate QMutPy inserts is the first item of a Python set, whose order "
  "changes between runs. For each tool, the mutants of one run are judged by both oracles.</li>")
# qtest twins: verdict copied, counted as executed (qtest logs of Part A)
def _twins(pat):
    e = t = 0
    for f in glob.glob(os.path.join(R, pat)):
        s = rd(f)
        e += int(re.search(r"Executed Mutants\s*:\s*(\d+)", s).group(1))
        m = re.search(r"Verdicts Copied \(twins\)\s*:\s*(\d+)", s); t += int(m.group(1)) if m else 0
    return t, e
# operator: qtest logs of the 2026-12-18 rerun after drop_equivalent (8 equivalent mutants removed: 1997 executed instead of 2005)
TWB, TWO = _twins(os.path.join("partA", "qtest", "*_strong.txt")), _twins(os.path.join("..", "rerun_2026-12_dropequiv", "operator", "*_strong.txt"))
assert TWB == (515, 1609) and TWO == (668, 1997), (TWB, TWO)
# the same twin rule applied to Muskit and QMutPy (twins/twins_check.py; its qtest counts must match the logs)
TC = json.load(open(os.path.join(HERE, "twins", "twins_check.json")))
# twins_check.json is the November check (old operator filter: 2005 executed, 668 twins); the twin count is unchanged, 8 mutants fewer are executed
assert TC["qtest"]["behavioural"] == [TWB[1], TWB[0]] and TC["qtest"]["operator"] == [TWO[1] + 8, TWO[0]]
assert len({tuple(v) for v in TC["Muskit"].values()}) == 1 and len(TC["Muskit"]) == 3
MKT = list(TC["Muskit"].values())[0]; QMT = TC["QMutPy"]["behavioural"]
assert QMT == TC["QMutPy"]["operator"] and QMT[2] == 0 and MKT[0] == 1943 and QMT[0] == 966
QF = json.load(open(os.path.join(os.path.dirname(HERE), "qtest_source_facts.json")))["checks"]      # facts recorded from the qtest source (the source is not part of this package)
assert QF["mutant_filter_twins_copy_result"]
assert QF["plugin_no_twins_for_structural"]   # no twins for structural tests
assert _twins(os.path.join("partA_structural", "qtest", "*_structural_exact.txt"))[0] == 0
W("<li><b>qtest twins.</b> Mutants whose circuits differ only in the order of gates on different qubits are twins: qtest runs "
  "the test on one of them and copies the verdict to the others. Twins have the same operator, so the copied verdict is exact, "
  "not an estimate. They still count as executed (Part A: %d of %d behavioural, "
  "%d of %d operator). Twins are not used before structural tests. Muskit and QMutPy do not group twins; by the same "
  "rule they have %d of %d and %d of %d.</li>" % (TWB + TWO + (MKT[1], MKT[0], QMT[1], QMT[0])))
W("<li><b>Machine.</b> All times come from one laptop (%s), on AC power, high-performance power plan.</li>" % CPU)
W("</ul>")

CSS = """
@page { size: A4 portrait; margin: 13mm 13mm; }
body { font-family: 'Segoe UI', Arial, sans-serif; color: #222; font-size: 10pt; }
h2 { font-size: 14pt; margin: 10px 0 6px; }
table { border-collapse: collapse; width: 100%; margin: 6px 0 6px; font-size: 8.6pt; }
th { background: #eee; text-align: left; padding: 3px 5px; border: 1px solid #999; }
td { padding: 2px 5px; border: 1px solid #999; vertical-align: top; }
td:last-child { white-space: nowrap; }
ul { margin: 2px 0 4px 18px; padding: 0; } li { margin: 4px 0; }
"""
html = '<!doctype html><html><head><meta charset="utf-8"><title>Setup</title><style>%s</style></head><body>%s</body></html>' % (CSS, "\n".join(H))
hp = os.path.join(HERE, "setup_page.html")
open(hp, "w", encoding="utf-8").write(html)
pdf = os.path.join(HERE, "setup_page.pdf")
subprocess.run([r"C:\Program Files\Google\Chrome\Application\chrome.exe", "--headless", "--disable-gpu", "--no-pdf-header-footer",
                "--print-to-pdf=" + pdf, "file:///" + hp.replace("\\", "/").replace(" ", "%20")], check=True, timeout=120)
print("versions", V, "MutPy", MUTPY, "CPU", CPU, "sessions", len(rows), "harness files", len(harness))
print("wrote", pdf)
