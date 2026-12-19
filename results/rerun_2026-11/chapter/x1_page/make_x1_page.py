"""Builds x1_page.pdf: section X.1 of the experiments chapter:
  - a column: executed mutants that cannot change the output (strong-oracle survivors),
  - Muskit counted on ONE generation judged by both oracles (its rotation angles are random),
  - QMutPy on Python 3.7 (its insertion operators do not compile under 3.8), crashing mutants counted as invalid.
Every number is read from saved files:
  results/rerun_2026-11/partA/qtest/<circuit>_{strong,weak}.txt
  results/rerun_2026-11/partA_qmutpy_py37/<circuit>_{strong,weak}.txt, killed_rerun.csv (classify_kills.py) and
  behavioural_paired.csv (pair_oracles.py: the strong run's mutants judged by both oracles; qmutpy37 env)
  x1_page/inputs/muskit_paired_seed{0,1,2}.csv (scripts/muskit_paired.py, Muskit env)
Run: python results/rerun_2026-11/chapter/x1_page/make_x1_page.py   (needs matplotlib and Chrome)"""
import csv, html as htmlmod, json, os, re, subprocess, sys
from collections import Counter
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, ROOT)
from bench.parse_results import PARSERS

A = os.path.join(ROOT, "results", "rerun_2026-11", "partA")
INP = os.path.join(HERE, "inputs")
FIG = os.path.join(HERE, "figures")
os.makedirs(FIG, exist_ok=True)
CIRCS = ["bell", "qrng", "ghz", "dj", "grover", "qft", "param", "vqc", "shor"]
SEED = 0  # the Muskit generation shown in the tables; seeds 0-2 give the range in the note


def parsed(tool, c, k):
    return PARSERS[tool](open(os.path.join(A, tool, "%s_%s.txt" % (c, k)), encoding="utf-8", errors="replace").read())


def total(tool, k, key):
    return sum(parsed(tool, c, k)[key] for c in CIRCS)


qt = dict(gen=total("qtest", "strong", "generated"), filt=total("qtest", "strong", "filtered"),
          exe=total("qtest", "strong", "executed"), ks=total("qtest", "strong", "killed"),
          kw=total("qtest", "weak", "killed"), inv=0)

# partA_qmutpy_py37/: MutPy 0.6.1 on Python 3.7.9 with qiskit-terra 0.24.2 (qmutpy37 env). Under Python 3.8 its insertion
# operators (QGI, QMI) do not compile. Kills that are not an AssertionError (classify_kills.py) are crashes -> invalid.
Q37 = os.path.join(ROOT, "results", "rerun_2026-11", "partA_qmutpy_py37")


def q37(c, k, key):
    t = open(os.path.join(Q37, "%s_%s.txt" % (c, k)), encoding="utf-8", errors="replace").read()
    return int(re.search(r"^   - %s: (\d+)" % key, t, re.M).group(1))


kills = list(csv.DictReader(open(os.path.join(Q37, "killed_rerun.csv"))))
assert all(r["outcome"] in ("AssertionError", "CircuitError", "NameError") for r in kills), "unexpected re-run outcome"
crashes = {k: [r for r in kills if r["oracle"] == k and r["outcome"] != "AssertionError"] for k in ("weak", "strong")}
assert len(crashes["weak"]) == len(crashes["strong"])
for k in ("weak", "strong"):
    assert sum(q37(c, k, "all") for c in CIRCS) == sum(q37(c, "strong", "all") for c in CIRCS)
    assert sum(q37(c, k, "incompetent") for c in CIRCS) == sum(q37(c, "strong", "incompetent") for c in CIRCS)
    assert sum(q37(c, k, "timeout") for c in CIRCS) == 0
qm_gen, qm_inc, qm_crash = sum(q37(c, "strong", "all") for c in CIRCS), sum(q37(c, "strong", "incompetent") for c in CIRCS), len(crashes["strong"])
qm = dict(gen=qm_gen, inc=qm_inc, crash=qm_crash, inv=qm_inc + qm_crash, filt=0, exe=qm_gen - qm_inc - qm_crash,
          ks=sum(r["outcome"] == "AssertionError" for r in kills if r["oracle"] == "strong"))
# paired: QMutPy picks the inserted gate at random, so its weak run has slightly different insertions; the weak verdicts
# are taken on the strong run's mutants (behavioural_paired.csv), as for Muskit (one generation, both oracles)
QPB = list(csv.DictReader(open(os.path.join(Q37, "behavioural_paired.csv"))))
assert sum(r["strong"] == "killed" for r in QPB) == qm["ks"] and sum(r["strong"] == "crash" for r in QPB) == qm_crash
assert sum(r["strong"] == "incompetent" for r in QPB) == qm_inc and len(QPB) == qm_gen
assert not [r for r in QPB if r["weak"] == "killed" and r["strong"] != "killed"]
qm["kw"] = sum(r["weak"] == "killed" for r in QPB)
assert qm["ks"] == sum(q37(c, "strong", "killed") for c in CIRCS) - qm_crash
crash_kind = Counter("name" if r["outcome"] == "NameError" else "angle" for r in crashes["strong"])
assert all("Invalid bit index" in r["detail"] for r in crashes["strong"] if r["outcome"] == "CircuitError")
assert all("ClassicalRegister" in r["detail"] for r in crashes["strong"] if r["outcome"] == "NameError")

def muskit(seed):
    rows = list(csv.DictReader(open(os.path.join(INP, "muskit_paired_seed%d.csv" % seed))))
    ok = [r for r in rows if r["strong"] != "error"]
    assert not [r for r in ok if r["weak"] == "killed" and r["strong"] != "killed"], "weak kill not in strong kills"
    return dict(gen=len(rows), inv=len(rows) - len(ok), filt=0, exe=len(ok),
                ks=sum(r["strong"] == "killed" for r in ok), kw=sum(r["weak"] == "killed" for r in ok), rows=rows)


mk_all = [muskit(s) for s in (0, 1, 2)]
mk = mk_all[SEED]
mk_add_ne = sum(1 for r in mk["rows"] if r["strong"] == "survived" and r["cat"] == "Add")

for d in (qt, mk, qm):
    d["ne"] = d["exe"] - d["ks"]          # executed, strong oracle does not kill = cannot change the output
    d["eff"] = d["ks"]                    # mutants that can change the output


def pct(n, d):
    return 100.0 * n / d


plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
TC = {"qtest": "#2b6cb0", "Muskit": "#dd883d", "QMutPy": "#7a68b3"}
TOOLS = [("qtest", qt), ("Muskit", mk), ("QMutPy", qm)]

# X.1b: what happens to the generated mutants
fig, ax = plt.subplots(figsize=(7.2, 2.6))
segs = [("executed, can change the output", "eff", "#3a8a5c", None),
        ("executed, cannot change the output from |0…0>", "ne", "#f0b44c", None),
        ("filtered", "filt", "#b7c4cf", None),
        ("invalid", "inv", "#c0504d", None)]
ys = list(range(len(TOOLS)))[::-1]
for (name, d), y in zip(TOOLS, ys):
    left = 0
    for lab, key, col, h in segs:
        ax.barh(y, d[key], left=left, color=col, height=0.62, label=lab if y == ys[0] else None)
        if key == "ne" and d[key]:
            ax.text(left + d[key] / 2, y, str(d[key]), ha="center", va="center", fontsize=7.5, color="#222")
        left += d[key]
    ax.text(left + 25, y, "%d generated" % d["gen"], va="center", fontsize=8)
ax.set_yticks(ys); ax.set_yticklabels([t for t, _ in TOOLS])
ax.set_xlim(0, 2500); ax.set_xlabel("mutants")
ax.legend(ncol=2, fontsize=7.5, frameon=False, loc="upper center", bbox_to_anchor=(0.5, 1.3))
fig.text(0.01, 0.01, "Tools generate different mutants, so scores are shown per tool and are not a ranking.", fontsize=6.5, color="#666")
fig.tight_layout(rect=(0, 0.04, 1, 1))
fig.savefig(os.path.join(FIG, "x1b.png"), dpi=200); plt.close(fig)

# X.1a: scores
BARS = [("qtest", qt["ks"], qt["kw"], qt["exe"], TC["qtest"], None),
        ("Muskit", mk["ks"], mk["kw"], mk["exe"], TC["Muskit"], None),
        ("QMutPy", qm["ks"], qm["kw"], qm["exe"], TC["QMutPy"], None)]
fig, ax = plt.subplots(figsize=(7.2, 2.9))
w = 0.25
for i, (lab, ks, kw, ex, col, hat) in enumerate(BARS):
    xs = [0 + (i - 1) * w, 1 + (i - 1) * w]
    vals = [pct(ks, ex), pct(kw, ex)]
    ax.bar(xs, vals, width=w, color=col, hatch=hat, edgecolor="white" if not hat else "#7a68b3", linewidth=0.5, label=lab)
    for x, v in zip(xs, vals):
        ax.text(x, v + 1.5, "%.1f" % v, ha="center", fontsize=7)
ax.set_xticks([0, 1]); ax.set_xticklabels(["strong oracle", "weak oracle"]); ax.set_ylim(0, 112); ax.set_ylabel("score (%)")
ax.legend(ncol=3, fontsize=7.5, frameon=False, loc="upper center", bbox_to_anchor=(0.5, 1.17))
fig.text(0.01, 0.01, "Tools generate different mutants, so scores are shown per tool and are not a ranking.", fontsize=6.5, color="#666")
fig.tight_layout(rect=(0, 0.04, 1, 1))
fig.savefig(os.path.join(FIG, "x1a.png"), dpi=200); plt.close(fig)

H = []
W = H.append
W("<h2>X.1 Mutants: quantity and quality</h2>")
W('<p class="q"><b>Question.</b> For the same circuit and the same developer test, how many mutants does each tool produce, '
  'how many of them are usable, how many are actually run, and what do the tests do with them?</p>')
W("<p><b>Results</b>, behavioural tests (strong and weak oracles).</p>")
W("<table><tr><th>tool</th><th>generated</th><th>invalid</th><th>filtered</th><th>executed</th>"
  "<th>executed, cannot change the output from |0&hellip;0&gt;</th></tr>")
W("<tr><td>qtest</td><td>%d</td><td>0 (none reported)</td><td>%d</td><td>%d</td><td>0</td></tr>" % (qt["gen"], qt["filt"], qt["exe"]))
W("<tr><td>Muskit</td><td>%d</td><td>%d</td><td>0</td><td>%d</td><td><b>%d</b> (%.0f%%)</td></tr>" % (
    mk["gen"], mk["inv"], mk["exe"], mk["ne"], pct(mk["ne"], mk["exe"])))
W("<tr><td>QMutPy</td><td>%d</td><td>%d (%d incompetent + %d crash)</td><td>0</td><td>%d</td><td><b>%d</b> (%.0f%%)</td></tr></table>" % (
    qm["gen"], qm["inv"], qm["inc"], qm["crash"], qm["exe"], qm["ne"], pct(qm["ne"], qm["exe"])))
W('<p class="note"><b>Invalid</b>: a generated mutant that never received a verdict: a Muskit build error, a QMutPy mutant classed '
  'incompetent, or a QMutPy mutant that crashes (see below).<br>'
  '<b>Executed, cannot change the output from |0&hellip;0&gt;</b>: an executed mutant the strong oracle does not kill, so its output from |0&hellip;0&gt; '
  'is the original one up to global phase, the kind qtest filters before running. Example (Muskit, Bell): <code>qc.ry(0.0, q[0])</code> '
  'inserted before <code>qc.h(q[0])</code>. Muskit and QMutPy do not report this number: we identified these mutants ourselves.</p>')
# qtest filtering depends on the test type (behavioural here, structural in the next section)
def qfilter(pattern):
    from glob import glob
    t = Counter()
    for f in glob(os.path.join(ROOT, "results", "rerun_2026-11", pattern)):
        txt = open(f, encoding="utf-8", errors="replace").read()
        t["filt"] += int(re.search(r"Filtered Out \(Pre-Oracle\)\s*:\s*(\d+)", txt).group(1))
        t["exe"] += int(re.search(r"Executed Mutants\s*:\s*(\d+)", txt).group(1))
        m = re.search(r"Verdicts Copied \(twins\)\s*:\s*(\d+)", txt)
        t["twins"] += int(m.group(1)) if m else 0
        for r, n in re.findall(r"^\s+- (\w+)\s*:\s*(\d+)\s*$", txt, re.M):
            t["r:" + r] += int(n)
    return t


fb, fs = qfilter("partA/qtest/*_strong.txt"), qfilter("partA_structural/qtest/*_structural_exact.txt")
fo = qfilter("../rerun_2026-12_dropequiv/operator/*_strong.txt")      # operator test after drop_equivalent (rerun 2026-12-18)
assert (fo["filt"], fo["r:duplicate"], fo["r:equivalent_circuit"], fs["filt"], fs["r:duplicate"]) == (47, 39, 8, 39, 39)
assert fb["filt"] == qt["filt"] and fb["exe"] == qt["exe"] and fs["filt"] + fs["exe"] == qt["gen"]
RN = dict(input_masked="input masked", duplicate="duplicate", equivalent_circuit="equivalent", global_phase="global phase")
reasons = lambda t: ", ".join("%s %d" % (RN[k[2:]], v) for k, v in sorted(((k, v) for k, v in t.items() if k.startswith("r:")), key=lambda x: -x[1]))
# fs: structural filter (duplicates only); operator tests: duplicates and equivalent mutants (fo)
W('<p class="note"><b>qtest filters according to the test type.</b> Before a behavioural test it removes %d mutants '
  '(%s); before an operator test it removes the %d duplicates and the %d equivalent mutants, before a structural test only the %d duplicates. Behavioural is where it removes the most, '
  'and every mutant qtest runs can change the output from |0&hellip;0&rang;.</p>' % (
      fb["filt"], reasons(fb), fo["r:duplicate"], fo["r:equivalent_circuit"], fs["filt"]))
assert qt["ne"] == 0 and qt["ks"] == qt["exe"]          # every mutant qtest runs is killed by the strong oracle
W('<figure><img src="figures/x1b.png"><figcaption>Figure X.1a: what happens to the generated mutants of each tool.</figcaption></figure>')

W("<table><tr><th>oracle</th><th>tool</th><th>killed</th><th>executed</th><th>score</th></tr>")
for k in ("strong", "weak"):
    kk = "k" + k[0]
    W("<tr><td>%s</td><td>qtest</td><td>%d</td><td>%d</td><td>%.1f%%</td></tr>" % (k, qt[kk], qt["exe"], pct(qt[kk], qt["exe"])))
    W("<tr><td>%s</td><td>Muskit</td><td>%d</td><td>%d</td><td>%.1f%%</td></tr>" % (k, mk[kk], mk["exe"], pct(mk[kk], mk["exe"])))
    W("<tr><td>%s</td><td>QMutPy</td><td>%d</td><td>%d</td><td>%.1f%%</td></tr>" % (k, qm[kk], qm["exe"], pct(qm[kk], qm["exe"])))
W("</table>")
W("<p>qtest&#39;s 100.0%% with the strong oracle follows from its filter: before a behavioural test it runs only mutants that change "
  "the output from |0&hellip;0&rang;, and the strong oracle checks that output in full. The score shows that the filter works, not "
  "that qtest&#39;s mutants are easier to kill. The comparison that matters is the share of each tool&#39;s executed mutants that "
  "cannot change the output (Figure X.1a).</p>" % ())
W('<p class="note"><b>QMutPy crashes</b>: %d mutants make the circuit fail to build, and MutPy counts the failed test as a kill. '
  '%d pass a rotation angle as a qubit (<code>qc.ry(0.5, 0)</code> becomes <code>qc.cz(0.5, 0)</code>); %d insert a measurement '
  'through a helper function that uses <code>ClassicalRegister</code> without importing it. We found them by re-running each killed '
  'mutant and counted them as invalid.</p>' % (qm["crash"], crash_kind["angle"], crash_kind["name"]))
W('<figure><img src="figures/x1a.png"><figcaption>Figure X.1b: score per tool and oracle.</figcaption></figure>')

CSS = """
@page { size: A4 portrait; margin: 13mm 13mm; }
body { font-family: 'Segoe UI', Arial, sans-serif; color: #222; font-size: 10pt; }
h2 { font-size: 14pt; margin: 0 0 6px; }
table { border-collapse: collapse; width: 100%; margin: 6px 0 2px; font-size: 8.8pt; }
tr { break-inside: avoid; }
th { background: #eee; text-align: left; padding: 3px 6px; border: 1px solid #999; }
td { padding: 3px 6px; border: 1px solid #999; vertical-align: top; }
.note { font-size: 8.2pt; color: #444; margin: 2px 0 8px; }
.q { margin: 4px 0; }
ol { margin: 2px 0 4px 18px; padding: 0; } li { margin: 2px 0; }
figure { margin: 6px 0 10px; text-align: center; break-inside: avoid; }
figure img { max-width: 100%; }
figcaption { font-size: 8.5pt; font-style: italic; color: #555; text-align: center; }
code { font-size: 8pt; background: #f3f3f3; padding: 0 2px; }
"""
html = '<!doctype html><html><head><meta charset="utf-8"><title>X.1 revised</title><style>%s</style></head><body>%s</body></html>' % (CSS, "\n".join(H))
hp = os.path.join(HERE, "x1_page.html")
open(hp, "w", encoding="utf-8").write(html)
pdf = os.path.join(HERE, "x1_page.pdf")
subprocess.run([r"C:\Program Files\Google\Chrome\Application\chrome.exe", "--headless", "--disable-gpu", "--no-pdf-header-footer",
                "--print-to-pdf=" + pdf, "file:///" + hp.replace("\\", "/").replace(" ", "%20")], check=True, timeout=120)
print("qtest", {k: v for k, v in qt.items()})
print("Muskit", {k: v for k, v in mk.items() if k != "rows"})
print("QMutPy", qm)
print("wrote", pdf)
