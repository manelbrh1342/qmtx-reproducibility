"""Builds test_types.pdf: the tree of test types (test case = input + oracle) with one plain-words Bell example
per oracle, and a state-vs-matrix comparison on Bell.
Bell matrix = Operator(h(0); cx(0,1)) as computed by Qiskit; its first column is Statevector(h(0); cx(0,1)).
Run: python results/rerun_2026-11/chapter/test_types/make_test_types.py   (needs numpy and Chrome)"""
import os, subprocess
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
r = 1 / np.sqrt(2)
BELL = np.array([[r, r, 0, 0], [0, 0, r, -r], [0, 0, r, r], [r, -r, 0, 0]])


def num(x):
    return "0" if abs(x) < 1e-12 else ("%.2f" % x)


def mat(m):
    return '<table class="m">%s</table>' % "".join(
        "<tr>%s</tr>" % "".join('<td class="%s">%s</td>' % ("c0" if j == 0 else "", num(m[i, j])) for j in range(4)) for i in range(4))


def vec(v):
    return '<table class="m">%s</table>' % "".join('<tr><td class="c0">%s</td></tr>' % num(x) for x in v)


def node(cls, title, sub="", kids=()):
    k = "<ul>%s</ul>" % "".join(kids) if kids else ""
    return '<li><div class="n %s"><div class="t">%s</div><div class="s">%s</div></div>%s</li>' % (cls, title, sub, k)


tree = node("root", "Test case = input + oracle", "", [
    node("type", "Behavioural", "checks the output statevector", [
        node("leaf", "weak", "probabilities only:<br>P(00) &gt; 0.4, P(11) &gt; 0.4,<br>P(01) = P(10) = 0"),
        node("leaf", "strong", "the full statevector<br>equals the expected one")]),
    node("type", "Operator", "checks the full matrix", [
        node("leaf", "weak", "the size of every entry<br>equals the expected one"),
        node("leaf", "strong", "the full matrix<br>equals the expected one")]),
    node("type", "Structural", "checks the gate list", [
        node("leaf", "loose", "<code>2 qubits<br>{h: 1, cx: 1}<br>depth 2</code>"),
        node("leaf", "exact", "<code>[h on 0,<br> cx on 0,1]</code>")]),
])

# printed values checked in Qiskit for h(0); cx(0,1)
DIFF = """<div class="vs"><div class="vh">Behavioural vs operator (Bell, n = 2 qubits)</div><div class="vrow">
<div class="vc"><div class="cap"><b>Behavioural</b>: the statevector, the output for the input |00&gt;</div>
<pre>Statevector(qc)
&rarr; [0.71, 0, 0, 0.71]

probabilities (weak oracle)
&rarr; {00: 50%, 11: 50%}</pre>
<div class="res">2<sup>n</sup> numbers: O(2<sup>n</sup>)</div></div>
<div class="vc"><div class="cap"><b>Operator</b>: the matrix, the output for every input (first column = the statevector)</div>
<pre>Operator(qc)
&rarr; [[0.71,  0.71, 0,     0   ],
    [0,     0,    0.71, -0.71],
    [0,     0,    0.71,  0.71],
    [0.71, -0.71, 0,     0   ]]</pre>
<div class="res">2<sup>n</sup> &times; 2<sup>n</sup> numbers: O(4<sup>n</sup>)</div></div>
</div></div>"""

H = ['<h2>Test types (examples on the Bell circuit: h on qubit 0, then cx on qubits 0, 1)</h2>',
     '<div class="tree"><ul>%s</ul></div>' % tree, DIFF]

CSS = """
@page { size: A4 landscape; margin: 12mm; }
body { font-family: 'Segoe UI', Arial, sans-serif; color: #222; font-size: 9.5pt; }
h2 { font-size: 14pt; margin: 0 0 10px; }
.tree ul { display: flex; justify-content: center; padding-top: 16px; position: relative; margin: 0; padding-left: 0; }
.tree > ul { padding-top: 0; }
.tree li { list-style: none; text-align: center; position: relative; padding: 16px 6px 0; }
.tree > ul > li { padding-top: 0; }
.tree li::before, .tree li::after { content: ""; position: absolute; top: 0; right: 50%; width: 50%; height: 16px; border-top: 1.5px solid #888; }
.tree li::after { right: auto; left: 50%; border-left: 1.5px solid #888; }
.tree li:first-child::before, .tree li:last-child::after { border: 0 none; }
.tree li:last-child::before { border-right: 1.5px solid #888; }
.tree > ul > li::before, .tree > ul > li::after { display: none; }
.tree ul ul::before { content: ""; position: absolute; top: 0; left: 50%; height: 16px; border-left: 1.5px solid #888; }
.n { display: inline-block; border: 1.5px solid #888; border-radius: 6px; padding: 5px 10px; background: #fff; }
.root { border: 2px solid #444; background: #f4f4f4; font-size: 11pt; padding: 6px 18px; }
.root .s { display: none; }
.type .t { font-weight: 700; font-size: 11pt; }
.type .s { color: #444; font-size: 8.8pt; }
.leaf { border-color: #2b6cb0; background: #f3f7fc; }
.leaf .t { font-weight: 600; }
code { font-family: Consolas, monospace; font-size: 8.5pt; }
.leaf .s { font-size: 8.5pt; margin-top: 2px; white-space: nowrap; }
.vs { margin: 20px auto 0; width: 70%; border: 1.5px solid #888; border-radius: 6px; padding: 8px 12px; }
.vh { font-weight: 700; font-size: 11pt; margin-bottom: 6px; }
.vrow { display: flex; gap: 30px; }
.vc { flex: 1; }
.cap { font-size: 9pt; margin-bottom: 5px; min-height: 2.6em; }
table.m { border-collapse: collapse; font-family: Consolas, monospace; font-size: 9pt; }
table.m td { border: 1px solid #ccc; padding: 2px 7px; text-align: right; min-width: 30px; }
td.c0 { background: #e3eefb; }
pre { font-family: Consolas, monospace; font-size: 9.5pt; background: #f4f6f9; padding: 6px 9px; margin: 0; border-radius: 4px; }
.res { font-size: 9.5pt; margin-top: 6px; font-weight: 600; }
"""
html = '<!doctype html><html><head><meta charset="utf-8"><title>Test types</title><style>%s</style></head><body>%s</body></html>' % (CSS, "\n".join(H))
hp = os.path.join(HERE, "test_types.html")
open(hp, "w", encoding="utf-8").write(html)
pdf = os.path.join(HERE, "test_types.pdf")
subprocess.run([r"C:\Program Files\Google\Chrome\Application\chrome.exe", "--headless", "--disable-gpu", "--no-pdf-header-footer",
                "--print-to-pdf=" + pdf, "file:///" + hp.replace("\\", "/").replace(" ", "%20")], check=True, timeout=120)
print("wrote", pdf)
