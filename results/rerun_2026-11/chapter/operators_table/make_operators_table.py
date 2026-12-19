"""Builds operators_table.pdf: the mutation operators of qtest, Muskit and QMutPy, with one concrete example each
and the number of mutants each operator generated and ran on the 9 Part A circuits. Counts are read from:
  operators_table/qtest_generated_by_operator.json        (qtest_generated_by_operator.py)
  x1_page/inputs/qtest_weak_by_operator.json              (executed per operator)
  x1_page/inputs/muskit_paired_seed0.csv                  (Muskit, one generation)
  partA/qmutpy/<circuit>_weak.txt + x1_page/inputs/qmutpy_killed_rerun.csv (QMutPy)
Operator descriptions were read from the tools' source: qtest_src/qtest/mutants.py and gates.py,
muskit/.venv/.../Muskit/functionalities.py and QuantumGates.py, qmutpy/.venv/.../mutpy/operators/qgates.py and qmeasurements.py.
Run: python results/rerun_2026-11/chapter/operators_table/make_operators_table.py   (needs Chrome)"""
import csv, json, os, re, subprocess
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
CH = os.path.dirname(HERE)
A = os.path.join(CH, "..", "partA")
X1 = os.path.join(CH, "x1_page", "inputs")
CIRCS = ["bell", "qrng", "ghz", "dj", "grover", "qft", "param", "vqc", "shor"]

qg = json.load(open(os.path.join(HERE, "qtest_generated_by_operator.json")))
qe = {k: v["executed"] for k, v in json.load(open(os.path.join(X1, "qtest_weak_by_operator.json"))).items()}
mrows = list(csv.DictReader(open(os.path.join(X1, "muskit_paired_seed0.csv"))))
mg = Counter(r["cat"] for r in mrows)
me = Counter(r["cat"] for r in mrows if r["strong"] != "error")
hdr = re.compile(r"^\s+- \[#\s*(\d+)\] (\w+) ")
pg, pinc = Counter(), Counter()
for c in CIRCS:
    op = None
    for line in open(os.path.join(A, "qmutpy", "%s_weak.txt" % c), encoding="utf-8", errors="replace"):
        m = hdr.match(line)
        if m:
            op = m.group(2)
        if re.search(r"\] (killed|survived|incompetent|timeout)\b", line):
            pg[op] += 1
            if "] incompetent" in line:
                pinc[op] += 1
crash = Counter(r["op"] for r in csv.DictReader(open(os.path.join(X1, "qmutpy_killed_rerun.csv")))
                if r["oracle"] == "weak" and r["outcome"] != "AssertionError")
pe = {o: pg[o] - pinc[o] - crash[o] for o in ("QGD", "QGI", "QGR", "QMD", "QMI")}
assert sum(qg.values()) == 2044 and sum(qe.values()) == 1609 and sum(mg.values()) == 2000 and sum(pg.values()) == 1157


def n(g, e):
    return "%d" % g, "%d" % e


ROWS = [
    ("qtest", "deletion", "removes one gate", "<code>h(0)</code> removed", *n(qg["deletion"], qe["deletion"])),
    ("", "replacement", "swaps a gate for another registry gate with the same qubits and angles, or a smaller one on a subset of its qubits (25-gate registry)",
     "<code>h(0)</code> &rarr; <code>x(0)</code>; <code>cx(0,1)</code> &rarr; <code>x(1)</code>", *n(qg["replacement"], qe["replacement"])),
    ("", "parameter negation", "flips the sign of one angle", "<code>ry(0.5,0)</code> &rarr; <code>ry(-0.5,0)</code>", *n(qg["param_negation"], qe["param_negation"])),
    ("", "parameter perturbation", "adds 0.01 to one angle", "<code>ry(0.5,0)</code> &rarr; <code>ry(0.51,0)</code>", *n(qg["param_perturbation"], qe["param_perturbation"])),
    ("", "qubit swap", "swaps two qubits of a multi-qubit gate", "<code>cx(0,1)</code> &rarr; <code>cx(1,0)</code>", *n(qg["qubit_swap"], qe["qubit_swap"])),
    ("", "gate insertion", "inserts x, y, z, h or s on any qubit, cx or cz on a pair a gate already uses, ccx on such a triple, at every position",
     "<code>z(0)</code> inserted after <code>h(0)</code>", *n(qg["gate_insertion"], qe["gate_insertion"])),
    ("", "control flip", "makes a control fire on |0&gt; instead of |1&gt;", "<code>cx(0,1)</code> &rarr; <code>x(0); cx(0,1); x(0)</code>", *n(qg["control_flip"], qe["control_flip"])),
    ("Muskit", "Add", "inserts each of its 19 gates in every gap between lines of the script; angle picked at random from 0, &pi;/2, &pi;, 3&pi;/2",
     "<code>ry(0.0, q[0])</code> before <code>h(q[0])</code>", *n(mg["Add"], me["Add"])),
    ("", "Remove", "deletes one gate line", "<code>h(q[0])</code> removed", *n(mg["Remove"], me["Remove"])),
    ("", "Replace", "swaps a gate for every other gate acting on the same number of qubits; random angle as above",
     "<code>h(q[0])</code> &rarr; <code>p(&pi;, q[0])</code>; <code>cx</code> &rarr; <code>swap</code>", *n(mg["Replace"], me["Replace"])),
    ("QMutPy", "QGD, gate deletion", "replaces a gate call by <code>pass</code>", "<code>qc.h(0)</code> &rarr; <code>pass</code>", *n(pg["QGD"], pe["QGD"])),
    ("", "QGR, gate replacement", "swaps a gate for another whose Qiskit method takes the same number of arguments, whatever their meaning",
     "<code>h(0)</code> &rarr; <code>x(0)</code>; <code>ry(0.5,0)</code> &rarr; <code>cz(0.5,0)</code> (crashes)", *n(pg["QGR"], pe["QGR"])),
    ("", "QGI, gate insertion", "adds a gate of the same argument count after a gate, through an inserted helper function",
     "<code>h(0)</code> &rarr; <code>h(0); tdg(0)</code>", *n(pg["QGI"], pe["QGI"])),
    ("", "QMI, measurement insertion", "adds a measurement after a gate", "measure qubit 2 after a gate", *n(pg["QMI"], pe["QMI"])),
    ("", "QMD, measurement deletion", "removes a <code>measure</code> call", "(no measurements in our circuits)", *n(pg["QMD"], pe["QMD"])),
]

H = ["<h2>Mutation operators of qtest, Muskit and QMutPy</h2>",
     '<p class="sub">Examples on Bell (<code>h(0); cx(0,1)</code>) or VQC (<code>ry(0.5,0)</code>). '
     '</p>',
     "<table><tr><th>tool</th><th>operator</th><th>what it does</th><th>example</th></tr>"]
for i, (t, op, what, ex, g, e) in enumerate(ROWS):
    first = t != ""
    H.append('<tr class="%s"><td><b>%s</b></td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
        "top" if first and i else "", t, op, what, ex))
H.append("</table>")
H.append('<p class="note">QMutPy: QGI and QMI mutants do not compile under Python 3.8. Some QGR mutants crash when the circuit '
         'is built (for example <code>cz(0.5,0)</code>) and are not counted as executed.<br>'
         'Muskit: some mutants fail to build (for example a 3-qubit gate inserted into a 2-qubit circuit).</p>')
CSS = """
@page { size: A4 landscape; margin: 11mm; }
body { font-family: 'Segoe UI', Arial, sans-serif; color: #222; font-size: 9.5pt; }
h2 { font-size: 14pt; margin: 0 0 2px; }
.sub { margin: 0 0 6px; color: #444; }
table { border-collapse: collapse; width: 100%; font-size: 8.8pt; }
th { background: #eee; text-align: left; padding: 3px 6px; border: 1px solid #999; }
td { padding: 3px 6px; border: 1px solid #bbb; vertical-align: top; }
tr.top td { border-top: 2px solid #444; }
td.r { text-align: right; white-space: nowrap; }
code { font-size: 8.3pt; background: #f3f3f3; padding: 0 2px; white-space: nowrap; }
.note { font-size: 8.2pt; color: #444; margin: 5px 0 0; }
"""
html = '<!doctype html><html><head><meta charset="utf-8"><title>Mutation operators</title><style>%s</style></head><body>%s</body></html>' % (CSS, "\n".join(H))
hp = os.path.join(HERE, "operators_table.html")
open(hp, "w", encoding="utf-8").write(html)
pdf = os.path.join(HERE, "operators_table.pdf")
subprocess.run([r"C:\Program Files\Google\Chrome\Application\chrome.exe", "--headless", "--disable-gpu", "--no-pdf-header-footer",
                "--print-to-pdf=" + pdf, "file:///" + hp.replace("\\", "/").replace(" ", "%20")], check=True, timeout=120)
print("wrote", pdf, {k: (pg[k], pe[k]) for k in pg}, dict(mg), dict(me))
