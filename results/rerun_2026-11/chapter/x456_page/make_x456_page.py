"""Builds x456_page.pdf: X.4 Limitations, X.5 Tools not compared, X.6 Threats to validity.
Every checkable statement is checked before printing:
  - qubit counts: each circuit is built (bench/circuits_src/<c>.py, in qtest's environment) and its width read;
  - qtest limits: read from the qtest source (Desktop/qtest): the statevector limit,
    the unitary-only check and the 'undetermined' label;
  - session difference of the timing runs: recomputed from x3_time (same rule as X.3: per kind, tool and oracle,
    sum over the circuits of the median of 3 runs in each session).
X.5 is not computed: it rests on reading each tool's code or paper (QCRMut: our runs, README.md; QuMuS:
results/QUMUS_SUMMARY.md; Planner, TBE, QUMUG: archive/earlier_comparison/notes/state of the art notes.md;
QuanForge: its paper, arXiv 2604.20706, and its repository, github.com/MinqiShao/QuanForge).
Run: python results/rerun_2026-11/chapter/x456_page/make_x456_page.py   (needs Chrome)"""
import json, os, re, statistics, subprocess, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
R = os.path.join(ROOT, "results", "rerun_2026-11")
sys.path.insert(0, os.path.dirname(HERE))
import op_update          # qtest operator runs after drop_equivalent (2026-12-18 rerun)
XT = os.path.join(R, "x3_time")
QFACTS = json.load(open(os.path.join(os.path.dirname(HERE), "qtest_source_facts.json")))      # facts recorded from the qtest source (the source is not part of this package)
CIRCS = ["bell", "qrng", "ghz", "dj", "grover", "qft", "param", "shor", "vqc"]

out = subprocess.run([sys.executable, "-c",
                      "import importlib, json; print(json.dumps({c: importlib.import_module('bench.circuits_src.' + c).build().num_qubits "
                      "for c in %r}))" % CIRCS], cwd=ROOT, capture_output=True, text=True, check=True,
                     env=dict(os.environ, PYTHONPATH=ROOT)).stdout
Q = json.loads(out.strip().splitlines()[-1])
WIDEST = max(Q.values())
OVER4 = [c for c in CIRCS if Q[c] > 4]
assert OVER4 == ["shor"] and WIDEST == 8, Q

LIMIT = QFACTS["STATEVECTOR_QUBIT_LIMIT"]
assert QFACTS["checks"]["equivalence_undetermined_kept_and_run"]   # kept and run
assert QFACTS["checks"]["diagnosis_labels_undetermined_survivors"]   # survivors labelled
assert QFACTS["checks"]["oracle_rejects_non_unitary"]
assert WIDEST < LIMIT

SESS = {"behavioural": ("runs", "runs_s2"), "operator": ("runs_ops", "runs_ops_s2"), "structural": ("runs_ops", "runs_ops_s2")}
diff = []
for kind, (s1, s2) in SESS.items():
    tot = []
    for f in (s1, s2):
        cells = defaultdict(list)
        runs = [json.loads(l) for l in open(os.path.join(XT, f, "runs.jsonl"))]
        if kind == "operator":          # qtest operator runs of 2026-12-18 (after drop_equivalent) replace the November ones
            runs = [r for r in runs if not (r["tool"] == "qtest" and r.get("test") == "operator")] + op_update.new_runs(f)
        for r in runs:
            assert r["ok"]
            if r.get("test", "behavioural") == kind and r["mode"] == "real" and not (kind == "structural" and r["circuit"] == "shor"):
                cells[(r["tool"], r["oracle"], r["circuit"])].append(r["seconds"])
        t = defaultdict(float)
        for (tool, o, c), v in cells.items():
            assert len(v) == 3
            t[(tool, o)] += statistics.median(v)
        tot.append(t)
    assert set(tot[0]) == set(tot[1])
    diff += [abs(tot[0][k] - tot[1][k]) / min(tot[0][k], tot[1][k]) for k in tot[0]]
SPCT = round(100 * max(diff))
print("session differences per (kind, tool, oracle), largest first:", sorted(round(100 * d, 2) for d in diff)[-3:])

H = []
W = H.append
W("<h2>X.4 Limitations</h2>")
W("<p>qtest handles unitary circuits only: it rejects circuits with measurements, resets or classical control. Above %d qubits "
  "it does not simulate statevectors: it still drops mutants that are equivalent gate by gate, but cannot tell which mutants have "
  "no effect on the |0&hellip;0&rang; input, so it runs them all and reports a survivor as &ldquo;undetermined&rdquo;. The 9 circuits "
  "are small: only Shor has more than 4 qubits (%d), so this limit was never reached. Noise and hardware are left out: Muskit runs mutants only on an ideal simulator and "
  "QMutPy has no executor of its own, so qtest&#39;s noisy and hardware modes have nothing to be compared with.</p>"
  % (LIMIT, Q["shor"]))
W("<p>Behavioural tests are judged from |0&hellip;0&rang; only, so a mutant that changes the circuit only for other inputs is filtered rather than reported as a survivor. Accepting tests that declare their own inputs, and skipping this filter for them, is future work.</p>")
# noise/hardware: Muskit's executor uses the ideal qasm_simulator only; MutPy has no noise or backend code; qtest has both modes
_mk = open(os.path.join(ROOT, "envs", "muskit", "Lib", "site-packages", "Muskit", "functionalities.py"), encoding="utf-8").read()
assert "qasm_simulator" in _mk and "noise" not in _mk.lower() and "ibmq" not in _mk.lower()
_mp = os.path.join(ROOT, "envs", "qmutpy37", "Lib", "site-packages", "mutpy")
assert not any(re.search(r"noise|get_backend|ibmq", open(os.path.join(d, f), encoding="utf-8", errors="replace").read(), re.I)
               for d, _, fs in os.walk(_mp) for f in fs if f.endswith(".py"))
assert QFACTS["checks"]["oracle_has_noisy_and_hardware_modes"]

W("<h2>X.5 Tools not compared</h2>")
W("<table><tr><th>tool</th><th>reason for exclusion</th></tr>")
for tool, why in [
    ("QCRMut", "It judges mutants with its own chi-square test and not with the developer&#39;s test, so its scores cannot be "
               "compared. As released it crashes on all four 3-qubit circuits of our set."),
    ("Quantum Mutant Planner", "It is a planner and not a mutation testing tool: the caller declares each mutant, and it runs one "
               "expectation check instead of the developer&#39;s tests. It handles ideal unitary circuits only."),
    ("TBE (Transpiler-Based Equivalence)", "It filters surviving mutants by transpiling and comparing QASM. It neither generates mutants nor runs tests."),
    ("QuMuS", "A web application (Java back end, MongoDB) that decides killed or survived by comparing "
              "the mutant&#39;s output with the original&#39;s (a distance between counts, or the amplitudes), not by the developer&#39;s "
              "test. We read its code but could not run it."),
    ("QuanForge", "It targets quantum neural networks in PennyLane and kills a mutant by a statistical test on its accuracy over a "
                  "dataset, not with a developer&#39;s test on a Qiskit circuit."),
    ("QUMUG", "It searches for mutants that survive a given test suite, so its pool is biased toward survivors and its scores cannot be "
     "compared with tools that keep every mutant.")]:
    W("<tr><td><b>%s</b></td><td>%s</td></tr>" % (tool, why))
W("</table>")
assert sum(1 for c in CIRCS if Q[c] == 3) == 4          # "all four 3-qubit circuits"

W("<h2>X.6 Threats to validity</h2>")
W("<p>qtest is our own tool and we wrote the tests, including the strong test, so the detection results depend on them. "
  "Muskit&#39;s mutants are judged by our own script. Muskit&#39;s and QMutPy&#39;s mutants can differ between runs (Setup); "
  "for each, one run is judged by both oracles. The mutant pools and denominators differ between "
  "tools, so scores are not ranked. Times come from one machine; each command was timed in two sessions, whose totals differ by up to %d%%. "
  "The circuits are small (%d qubits "
  "at most).</p>" % (SPCT, WIDEST))

CSS = """
@page { size: A4 portrait; margin: 13mm 13mm; }
body { font-family: 'Segoe UI', Arial, sans-serif; color: #222; font-size: 10pt; }
h2 { font-size: 14pt; margin: 14px 0 6px; }
h2:first-child { margin-top: 0; }
table { border-collapse: collapse; width: 100%; margin: 6px 0 2px; font-size: 9pt; }
th { background: #eee; text-align: left; padding: 3px 5px; border: 1px solid #999; }
td { padding: 3px 5px; border: 1px solid #999; vertical-align: top; }
td:first-child { white-space: nowrap; }
"""
html = '<!doctype html><html><head><meta charset="utf-8"><title>X.4-X.6</title><style>%s</style></head><body>%s</body></html>' % (CSS, "\n".join(H))
hp = os.path.join(HERE, "x456_page.html")
open(hp, "w", encoding="utf-8").write(html)
pdf = os.path.join(HERE, "x456_page.pdf")
_before = os.path.getmtime(pdf) if os.path.exists(pdf) else 0
subprocess.run([r"C:\Program Files\Google\Chrome\Application\chrome.exe", "--headless", "--disable-gpu", "--no-pdf-header-footer",
                "--print-to-pdf=" + pdf, "file:///" + hp.replace("\\", "/").replace(" ", "%20")], check=True, timeout=120)
assert os.path.getmtime(pdf) > _before, "x456_page.pdf not rewritten: close it in the PDF viewer and run again"
print("qubits", Q, "limit", LIMIT, "sessions max diff %d%%" % SPCT)
print("wrote", pdf)
