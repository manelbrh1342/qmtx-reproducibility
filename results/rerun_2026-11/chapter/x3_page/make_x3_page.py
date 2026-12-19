"""Builds x3_page.pdf: section X.3 (time), the 9 circuits, behavioural, operator and structural test cases, both oracles.
Every number is read from saved files and checked before it is printed:
  x3_time/runs, runs_s2          - behavioural: two sessions of real and zero-mutant runs (x3_time/run_x3_time.py)
  x3_time/runs_ops, runs_ops_s2  - operator and structural: two sessions (x3_time/run_x3_time_ops.py)
  x3_time/qtest_profile.jsonl    - time inside qtest runs: developer test on mutants, diagnosis of survivors (run_qtest_profile.py)
  qtest OPERATOR runs and profile: rerun_2026-12_dropequiv/timing (op_update.py), taken on 2026-12-18 after the drop_equivalent change; they replace
    the November qtest operator runs of runs_ops / runs_ops_s2 and the operator rows of qtest_profile.jsonl. Muskit and QMutPy operator runs: 2026-12-08.
  x3_time/oracle_cost.jsonl      - cost of one test call on the original circuit, in each tool's environment (oracle_cost.py)
Definitions (also printed on the page):
  T = whole-process time of the tool's command, per circuit, median of the 6 runs (2 sessions x 3)
  F = whole-process time of the same command with zero mutants (fixed cost), per circuit, median of 6 runs
  G = mutants generated (X.1 counts)
  time per generated mutant = (sum over circuits of T - sum of F) / sum of G
A statement about the results is printed only in a form that holds in each session on its own and on the 6 runs together.
X.2 takes its time columns from the same runs (median of 6, strong/exact oracle), so the two sections show the same times.
The page is kept short: per-circuit times are in X.2 only.
Run: python results/rerun_2026-11/chapter/x3_page/make_x3_page.py   (needs matplotlib and Chrome)"""
import json, os, re, statistics, subprocess, sys
from collections import defaultdict
from itertools import combinations
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import op_update          # qtest operator runs after drop_equivalent (2026-12-18 rerun)
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
R = os.path.join(ROOT, "results", "rerun_2026-11")
XT = os.path.join(R, "x3_time")
FIG = os.path.join(HERE, "figures")
os.makedirs(FIG, exist_ok=True)
CIRCS = ["bell", "qrng", "ghz", "dj", "grover", "qft", "param", "shor", "vqc"]
NAME = {"bell": "Bell", "qrng": "QRNG", "ghz": "GHZ", "dj": "Deutsch-Jozsa", "grover": "Grover", "qft": "QFT",
        "param": "Parameterized", "shor": "Shor", "vqc": "VQC"}
QUBITS = {"bell": 2, "qrng": 3, "ghz": 3, "dj": 3, "grover": 2, "qft": 3, "param": 1, "shor": 8, "vqc": 4}
TOOLS = ["qtest", "Muskit", "QMutPy"]
KEY = {"qtest": "qtest", "Muskit": "muskit", "QMutPy": "qmutpy37"}
TC = {"qtest": "#2b6cb0", "Muskit": "#dd883d", "QMutPy": "#7a68b3"}      # as in x1_page / x2_page
KINDS = ["behavioural", "operator", "structural"]
ORA = {"behavioural": ("strong", "weak"), "operator": ("strong", "weak"), "structural": ("exact", "loose")}
SESS_DIRS = {"behavioural": ("runs", "runs_s2"), "operator": ("runs_ops", "runs_ops_s2"), "structural": ("runs_ops", "runs_ops_s2")}
# circuits summed in the totals: Muskit was not run on Shor with the structural tests (its test fails on the unmutated
# circuit after Muskit's QASM export), so the structural totals use the 8 other circuits for all three tools
CT = {"behavioural": CIRCS, "operator": CIRCS, "structural": [c for c in CIRCS if c != "shor"]}
RAN = lambda kind, t, c: not (kind == "structural" and t == "Muskit" and c == "shor")
# X.1 generated totals; structural: without Shor (qtest 490, Muskit 307, QMutPy 52 mutants on Shor)
GEXP = {"behavioural": {"qtest": 2044, "Muskit": 2000, "QMutPy": 1209}, "operator": {"qtest": 2044, "Muskit": 2000, "QMutPy": 1209},
        "structural": {"qtest": 2044 - 490, "Muskit": 2000 - 307, "QMutPy": 1209 - 52}}


def load(folder):
    runs = [json.loads(l) for l in open(os.path.join(XT, folder, "runs.jsonl"))]
    assert all(r["ok"] and (r["rc"] == 0 if isinstance(r["rc"], int) else all(x == 0 for x in r["rc"])) for r in runs), folder
    env = [json.loads(l) for l in open(os.path.join(XT, folder, "env.json"))]
    assert len(env) == 1, "%s/env.json holds more than one session" % folder
    assert "High performance" in env[0]["power_plan"] and env[0]["battery"] == "2", env   # 2 = on AC power
    cells = defaultdict(list)
    for r in runs:
        cells[(r.get("test", "behavioural"), r["tool"], r["circuit"], r["oracle"], r["mode"])].append(r)
    for k, rs in cells.items():
        assert sorted(r["rep"] for r in rs) == [1, 2, 3], k
        assert all(r["counts"]["generated"] == (0 if k[4] == "null" else rs[0]["counts"]["generated"]) for r in rs), k
    return dict(runs=runs, cells=cells, env=env[0])


S = {f: load(f) for f in ("runs", "runs_s2", "runs_ops", "runs_ops_s2")}
# qtest operator runs: replaced by the runs of 2026-12-18 (qtest after drop_equivalent; session 1 -> runs_ops, session 2 -> runs_ops_s2), one for one
NEWDAY = set()
for _f in ("runs_ops", "runs_ops_s2"):
    _new, _env = op_update.new_runs(_f), op_update.new_env(_f)
    assert all(r["ok"] and r["rc"] == [0] and (r["test"], r["tool"]) == ("operator", "qtest") for r in _new)
    assert "High performance" in _env["power_plan"] and _env["battery"] == "2" and _env["cpu"] == S[_f]["env"]["cpu"], _env      # AC power, same laptop
    assert _env["qtest_file"].lower().endswith(r"\qtest\qtest\__init__.py") and _env["qtest_status"] == "", _env      # recorded: qtest from the qtest repository, clean working tree
    NEWDAY.add(_env["when"][:10])
    _old = [r for r in S[_f]["runs"] if (r.get("test"), r["tool"]) == ("operator", "qtest")]
    assert len(_old) == len(_new) == 108
    S[_f]["runs"] = [r for r in S[_f]["runs"] if r not in _old] + _new
    for _k in [k for k in S[_f]["cells"] if k[:2] == ("operator", "qtest")]:
        del S[_f]["cells"][_k]
    for r in _new:
        S[_f]["cells"][("operator", "qtest", r["circuit"], r["oracle"], r["mode"])].append(r)
    for _k, _rs in S[_f]["cells"].items():
        if _k[:2] == ("operator", "qtest"):
            assert sorted(r["rep"] for r in _rs) == [1, 2, 3], _k
            assert all(r["counts"]["generated"] == (0 if _k[4] == "null" else _rs[0]["counts"]["generated"]) for r in _rs), _k
assert NEWDAY == {op_update.DATE_NEW}          # the two new qtest operator sessions were taken on the same day (2026-12-18)
assert len(S["runs"]["runs"]) == len(S["runs_s2"]["runs"]) == 3 * 9 * 3 * 2 * 2
assert len(S["runs_ops"]["runs"]) == len(S["runs_ops_s2"]["runs"]) == 3 * (9 * 6 - 1) * 2 * 2
CPU = S["runs"]["env"]["cpu"]
assert all(s["env"]["cpu"] == CPU for s in S.values())
DAYS = {kind: S[SESS_DIRS[kind][0]]["env"]["when"][:10] for kind in KINDS}
for kind in KINDS:
    assert S[SESS_DIRS[kind][1]]["env"]["when"][:10] == DAYS[kind]           # the two sessions of a kind: same day (Muskit, QMutPy: 2026-12-08)
assert DAYS["operator"] == op_update.DATE_OLD != op_update.DATE_NEW          # the qtest operator rows come from 2026-12-18, the others from 2026-12-08
NRUNS = sum(len(s["runs"]) for s in S.values())
for kind in KINDS:     # every (tool, circuit, oracle, mode) cell present in both sessions
    for f in SESS_DIRS[kind]:
        for t in TOOLS:
            for c in CIRCS:
                for o in ORA[kind]:
                    for m in ("real", "null"):
                        assert ((kind, KEY[t], c, o, m) in S[f]["cells"]) == RAN(kind, t, c), (f, kind, t, c, o, m)


def cellset(kind, which):
    """which: 0 or 1 = one session, 'pool' = both."""
    dirs = SESS_DIRS[kind] if which == "pool" else (SESS_DIRS[kind][which],)
    out = defaultdict(list)
    for f in dirs:
        for k, rs in S[f]["cells"].items():
            if k[0] == kind:
                out[k] += rs
    return out


def summarise(kind, cells):
    def med(t, c, o, mode, field="seconds"):
        rs = cells[(kind, KEY[t], c, o, mode)]
        return statistics.median(r[field] if field == "seconds" else r["counts"][field] for r in rs)
    D = {}
    for t in TOOLS:
        for c in CIRCS:
            if not RAN(kind, t, c):
                continue
            g = cells[(kind, KEY[t], c, ORA[kind][0], "real")][0]["counts"]["generated"]
            assert all(r["counts"]["generated"] == g for o in ORA[kind] for r in cells[(kind, KEY[t], c, o, "real")])
            for o in ORA[kind]:
                D[(t, c, o)] = dict(T=med(t, c, o, "real"), F=med(t, c, o, "null"), G=g)
    G = {t: sum(D[(t, c, ORA[kind][0])]["G"] for c in CT[kind]) for t in TOOLS}
    assert G == GEXP[kind], (kind, G)
    TOT = {}
    for t in TOOLS:
        for o in ORA[kind]:
            Tt = round(sum(D[(t, c, o)]["T"] for c in CT[kind]), 1)
            Ft = round(sum(D[(t, c, o)]["F"] for c in CT[kind]), 1)
            Wt = round(Tt - Ft, 1)
            TOT[(t, o)] = dict(T=Tt, F=Ft, W=Wt, ms=round(1000 * Wt / G[t], 1), share=round(100 * Ft / Tt))
            assert abs(1000 * Wt / G[t] - TOT[(t, o)]["ms"]) <= 0.05 + 1e-9
    QIN = {o: round(sum(med("QMutPy", c, o, "real", "inner_s") - med("QMutPy", c, o, "null", "inner_s") for c in CT[kind]), 1)
           for o in ORA[kind]}
    return dict(D=D, G=G, TOT=TOT, QIN=QIN)


P = {kind: summarise(kind, cellset(kind, "pool")) for kind in KINDS}
PS = {kind: [summarise(kind, cellset(kind, i))["TOT"] for i in (0, 1)] for kind in KINDS}
ALL = {kind: PS[kind] + [P[kind]["TOT"]] for kind in KINDS}          # each claim must hold in each of these
EXE = {kind: sum(cellset(kind, "pool")[(kind, "qtest", c, ORA[kind][0], "real")][0]["counts"]["executed"] for c in CT[kind]) for kind in KINDS}
FILT = {kind: P[kind]["G"]["qtest"] - EXE[kind] for kind in KINDS}
assert FILT["behavioural"] == 435 and EXE["operator"] == 1997 and FILT["operator"] == 47      # X.1 (operator: 39 duplicates + 8 equivalent)
FR = {kind: (min(v["F"] for v in P[kind]["D"].values()), max(v["F"] for v in P[kind]["D"].values())) for kind in KINDS}
# Mutant work T - F counts as measured only if, in each session and in the 6 runs together, it is larger than the
# difference between the two sessions' fixed costs F (DF). Otherwise only an upper bound is printed:
# per generated mutant < (largest T - F seen, at least 0, + DF) / G, rounded up to 0.1 ms.
import math
DF = {(k, x): abs(PS[k][0][x]["F"] - PS[k][1][x]["F"]) for k in KINDS for x in P[k]["TOT"]}
NM = {(k, x) for k in KINDS for x in P[k]["TOT"] if any(X[x]["W"] <= DF[(k, x)] for X in ALL[k])}
BOUND = {(k, x): math.ceil(10000 * (max(max(X[x]["W"] for X in ALL[k]), 0) + DF[(k, x)]) / P[k]["G"][x[0]]) / 10 for k, x in NM}
assert all(X[x]["W"] > DF[(k, x)] for k in KINDS for x in P[k]["TOT"] if (k, x) not in NM for X in ALL[k])
SESS = max(abs(PS[k][0][x]["T"] - PS[k][1][x]["T"]) / min(PS[k][0][x]["T"], PS[k][1][x]["T"]) for k in KINDS for x in P[k]["TOT"])
SESS_AT = max(((k, x) for k in KINDS for x in P[k]["TOT"]),
              key=lambda kx: abs(PS[kx[0]][0][kx[1]]["T"] - PS[kx[0]][1][kx[1]]["T"]) / min(PS[kx[0]][0][kx[1]]["T"], PS[kx[0]][1][kx[1]]["T"]))


def order_text(kind, metric, unit, fmt):
    """Order of the tools by a metric, stated only as far as it is the same in every session and for both oracles."""
    X = ALL[kind]
    if metric == "ms":   # a tool whose mutant work is not measurable is ranked by its upper bound, which must stay below the others
        for (k, (t, o)) in NM:
            if k == kind:
                assert all(BOUND[(k, (t, o))] < x[(u, o)]["ms"] for x in X for u in TOOLS if u != t and (k, (u, o)) not in NM), (k, t, o)
        X = [{x0: (dict(v, ms=-1) if (kind, x0) in NM else v) for x0, v in x.items()} for x in X]
    ranks = {tuple(sorted(TOOLS, key=lambda t: x[(t, o)][metric])) for x in X for o in ORA[kind]}
    val = lambda t: " / ".join(("under %.1f" % BOUND[(kind, (t, o))] if metric == "ms" and (kind, (t, o)) in NM
                                else fmt % P[kind]["TOT"][(t, o)][metric]) + unit for o in ORA[kind])
    if len(ranks) == 1:
        r = ranks.pop()
        return "%s (%s), then %s (%s), then %s (%s)" % (r[0], val(r[0]), r[1], val(r[1]), r[2], val(r[2])), True
    parts = []
    for a, b in combinations(TOOLS, 2):
        s = {x[(a, o)][metric] < x[(b, o)][metric] for x in X for o in ORA[kind]}
        parts.append(("%s below %s" % ((a, b) if s.pop() else (b, a))) if len(s) == 1 else "%s and %s change places" % (a, b))
    return "; ".join(parts) + " (%s)" % ", ".join("%s %s" % (t, val(t)) for t in TOOLS), False


def oracle_text(kind):
    o1, o2 = ORA[kind]
    out = []
    for t in TOOLS:
        d = [x[(t, o1)]["T"] - x[(t, o2)]["T"] for x in ALL[kind]]
        dp = P[kind]["TOT"][(t, o1)]["T"] - P[kind]["TOT"][(t, o2)]["T"]
        if min(d) > 1.0:
            out.append("%s %.1f s more with the %s oracle" % (t, dp, o1))
        elif max(d) < -1.0:
            out.append("%s %.1f s more with the %s oracle" % (t, -dp, o2))
        elif max(abs(v) for v in d) < 1.0:
            out.append("%s under 1 s apart" % t)
        else:
            out.append("%s %.1f to %.1f s more with the %s oracle, depending on the session" % (t, min(d), max(d), o1))
    return "; ".join(out)


PROF = defaultdict(list)
for _l in open(os.path.join(XT, "qtest_profile.jsonl")):
    r = json.loads(_l)
    assert r["rc"] == 0 and "test_s" in r, r
    if r["kind"] != "operator":                      # the November operator rows (old filter) are replaced by the 2026-12-18 ones
        PROF[(r["kind"], r["circuit"], r["oracle"])].append(r)
for _l in open(op_update.PROFILE):
    r = json.loads(_l)
    assert r["rc"] == 0 and "test_s" in r and r["kind"] == "operator", r
    PROF[(r["kind"], r["circuit"], r["oracle"])].append(r)
assert all(sorted(x["rep"] for x in v) == [1, 2, 3] for v in PROF.values()) and len(PROF) == 3 * 9 * 2
QP = {}
for kind in KINDS:
    for o in ORA[kind]:
        rs = [PROF[(kind, c, o)] for c in CT[kind]]
        for c, v in zip(CT[kind], rs):          # the profiled runs ran the same mutants as the timed runs
            assert all(x["executed"] == cellset(kind, "pool")[(kind, "qtest", c, o, "real")][0]["counts"]["executed"] for x in v)
            assert len({(x["test_n"], x["diag_n"]) for x in v}) == 1, (kind, c, o)
        QP[(kind, o)] = dict(test_s=round(sum(statistics.median(x["test_s"] for x in v) for v in rs), 1),
                             diag_s=round(sum(statistics.median(x["diag_s"] for x in v) for v in rs), 1),
                             test_n=sum(v[0]["test_n"] for v in rs), diag_n=sum(v[0]["diag_n"] for v in rs),
                             executed=sum(v[0]["executed"] for v in rs))

OC = {}
for l in open(os.path.join(XT, "oracle_cost.jsonl")):
    r = json.loads(l)
    OC[r["tool"]] = r
assert set(OC) == {"qtest", "muskit", "qmutpy37"}
ENVTXT = ", ".join("%s on Python %s with Qiskit %s" % (t, OC[KEY[t]]["python"], OC[KEY[t]]["qiskit"]) for t in TOOLS)
small = [OC[KEY[t]]["ms"]["%s|%s|%s" % (k, c, o)] for t in TOOLS for k in ("behavioural", "operator") for c in CIRCS if c != "shor"
         for o in ("strong", "weak")]
SHOR = {(t, k, o): OC[KEY[t]]["ms"]["%s|shor|%s" % (k, o)] for t in TOOLS for k in ("behavioural", "operator") for o in ("strong", "weak")}
# the claim "Shor costs more with the older Qiskit": every Shor call slower in Muskit's and QMutPy's environment than in qtest's
assert all(SHOR[(t, k, o)] > SHOR[("qtest", k, o)] for t in ("Muskit", "QMutPy") for k in ("behavioural", "operator") for o in ("strong", "weak"))


fig, axes = plt.subplots(1, 3, figsize=(7.4, 3.3))
SHORT = {"strong": "strong", "weak": "weak", "exact": "exact", "loose": "loose"}
for ax, kind in zip(axes, KINDS):
    xs, labs, grp = [], [], []
    x0 = 0.0
    ymax = max(x[(t, o)]["T"] for x in PS[kind] for t in TOOLS for o in ORA[kind])
    for t in TOOLS:
        xt = []
        for o in ORA[kind]:
            v = P[kind]["TOT"][(t, o)]
            ax.bar(x0, v["F"], color="#c9c9c9", edgecolor="none", width=0.7)
            if (kind, (t, o)) not in NM:
                ax.bar(x0, v["W"], bottom=v["F"], color=TC[t], edgecolor="none", width=0.7)
            for x in PS[kind]:
                ax.plot([x0 - 0.35, x0 + 0.35], [x[(t, o)]["T"]] * 2, color="#222", lw=1.1)
            hi = max(x[(t, o)]["T"] for x in PS[kind])
            ax.text(x0, hi + ymax * 0.02, "%.1f" % v["T"], ha="center", va="bottom", fontsize=6.5)
            xs.append(x0); labs.append(SHORT[o]); xt.append(x0)
            x0 += 1.2
        if any((kind, (t, o)) in NM for o in ORA[kind]):
            ax.text(sum(xt) / len(xt), ymax * 0.42, "mutant work\nnot measurable", ha="center", va="bottom", fontsize=5.8, color="#555")
        grp.append((t, sum(xt) / len(xt)))
        x0 += 0.9
    ax.set_xticks(xs); ax.set_xticklabels(labs, fontsize=5.8)
    for t, gx in grp:
        ax.text(gx, -0.13, t, transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=7, color=TC[t], fontweight="bold")
    ax.set_ylim(0, ymax * 1.28)
    ax.tick_params(axis="y", labelsize=6.5)
    ax.set_ylabel("seconds", fontsize=7)
    ax.set_title("%s (%s)" % (kind.capitalize(), "8 circuits, no Shor" if kind == "structural" else "9 circuits"), fontsize=8, loc="left")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
fig.legend(handles=[Patch(color="#c9c9c9", label="fixed cost F (zero mutants)")]
           + [Patch(color=TC[t], label="mutant work T \u2212 F (%s)" % t) for t in TOOLS]
           + [Line2D([0], [0], color="#222", lw=1.1, label="total in session 1 and 2")],
           loc="upper center", ncol=3, fontsize=6.5, frameon=False, bbox_to_anchor=(0.5, 1.0))
fig.tight_layout(rect=(0, 0.02, 1, 0.91))
fig.savefig(os.path.join(FIG, "x3_time.png"), dpi=200); plt.close(fig)

assert DAYS["operator"] == DAYS["structural"]      # Muskit/QMutPy operator and structural sessions (the qtest operator rows are from op_update.DATE_NEW)
H = []
W = H.append
W("<h2>X.3 Time</h2>")
W('<p class="q"><b>Question.</b> How long does each tool take on the same circuits and test cases, and how much of that '
  'is fixed cost rather than work on the mutants?</p>')
W("<ul>"
  "<li><b>T</b>: wall clock of the whole command, start to exit (qtest: <code>pytest</code>; QMutPy: <code>mut.py</code>; "
  "Muskit: our script, one process, two for structural tests, T = their sum).</li>"
  "<li><b>F</b>, fixed cost: the same command with zero mutants (start-up, imports, set-up).</li>"
  "<li><b>Per generated mutant</b> = (&Sigma;T &minus; &Sigma;F) / &Sigma;G, G = mutants generated. Generated, not executed: "
  "qtest discards %d of its %d mutants before a behavioural test without running them, and that work is in T &minus; F.</li>"
  "<li>Every command 3 times in each of 2 sessions; T and F = median of the 6 runs. %d runs, all "
  "reproducing the mutant counts of X.1.</li></ul>"
  % (FILT["behavioural"], GEXP["behavioural"]["qtest"], NRUNS))

W("<p>Table X.3a. Sums over 9 circuits (structural: 8, without Shor, as Muskit could not be run on it, X.1).</p>")
W("<table><tr><th rowspan='2'>test type</th><th rowspan='2'>tool</th><th rowspan='2'>G</th><th colspan='4'>strong / exact oracle</th>"
  "<th colspan='4'>weak / loose oracle</th></tr><tr>" + ("<th>T (s)</th><th>F (s)</th><th>T &minus; F (s)</th>"
  "<th>per mutant (ms)</th>") * 2 + "</tr>")
for kind in KINDS:
    for i, t in enumerate(TOOLS):
        first = "<td rowspan='3'><b>%s</b></td>" % kind if i == 0 else ""
        W("<tr class='%s'>%s<td>%s</td><td>%d</td>%s</tr>" % ("top" if i == 0 else "", first, t, P[kind]["G"][t], "".join(
            ("<td>%.1f</td><td>%.1f</td><td>%.1f*</td><td>under %.1f*</td>" % (tuple(P[kind]["TOT"][(t, o)][m] for m in ("T", "F", "W"))
                                                                          + (BOUND[(kind, (t, o))],))
             if (kind, (t, o)) in NM else
             "<td>%.1f</td><td>%.1f</td><td>%.1f</td><td>%.1f</td>" % tuple(P[kind]["TOT"][(t, o)][m] for m in ("T", "F", "W", "ms")))
            for o in ORA[kind])))
W("</table>")
assert {x for _, x in NM} <= {("qtest", "exact"), ("qtest", "loose")} and all(k == "structural" for k, _ in NM)
# QMutPy's own time for its mutants must match T - F (a check of the T - F method; not printed)
QCHK = max(abs(P[kind]["QIN"][o] - P[kind]["TOT"][("QMutPy", o)]["W"]) for kind in KINDS for o in ORA[kind])
assert QCHK < 1.0, QCHK
assert {x for _, x in NM} <= {("qtest", "exact"), ("qtest", "loose")} and all(k == "structural" for k, _ in NM)
SO = ORA["structural"]
MW = {o: round(max(max(X[("qtest", o)]["W"] for X in ALL["structural"]), 0), 1) for o in SO}
DQ = {o: round(DF[("structural", ("qtest", o))], 1) for o in SO}
for o in SO:     # the bound printed in the table follows from the values printed in the note
    assert math.ceil(round(10000 * (MW[o] + DQ[o]) / P["structural"]["G"]["qtest"], 6)) / 10 == BOUND[("structural", ("qtest", o))], o
QIN_S = {o: round(QP[("structural", o)]["test_s"] + QP[("structural", o)]["diag_s"], 1) for o in SO}
NEX = QP[("structural", "exact")]["executed"]
assert NEX == QP[("structural", "loose")]["executed"]
TQ = sorted({"%.1f" % P["structural"]["TOT"][("qtest", o)]["T"] for o in SO})
assert max(MW.values()) < max(DQ.values())                  # "at most x s" is below the session-to-session change
W('<p class="note">* Too small to measure: the mutants add at most %.1f s to a %s s run, but the same run with no mutants '
  'already varies by %.1f s from one session to the next. So the table gives an upper limit, not a value. Measured inside '
  'qtest, testing the %d structural mutants took %s s in all, about %.1f ms per mutant.</p>'
  % (max(MW.values()), "&ndash;".join(TQ), max(DQ.values()), NEX,
     "&ndash;".join(sorted({"%.1f" % v for v in QIN_S.values()})), 1000 * max(QIN_S.values()) / NEX))

W('<figure><img src="figures/x3_time.png"><figcaption>Figure X.3: total time, fixed cost in grey, mutant work in colour; '
  'black marks: total in session 1 and session 2.</figcaption></figure>')

# Shor and the operator test cases: what the totals hide (checked in each session and for both oracles)
SD = [summarise("operator", cellset("operator", i))["D"] for i in (0, 1)] + [P["operator"]["D"]]
NOSHOR = [{(t, o): sum(D[(t, c, o)]["T"] for c in CIRCS if c != "shor") for t in TOOLS for o in ORA["operator"]} for D in SD]
for X in NOSHOR:
    for o in ORA["operator"]:
        assert X[("qtest", o)] < X[("Muskit", o)] and X[("qtest", o)] < X[("QMutPy", o)], X
for X, TT in zip(SD, PS["operator"] + [P["operator"]["TOT"]]):
    for o in ORA["operator"]:
        assert TT[("QMutPy", o)]["T"] < TT[("qtest", o)]["T"]
        assert X[("qtest", "shor", o)]["T"] > 0.85 * TT[("qtest", o)]["T"]
GS = {t: P["operator"]["D"][(t, "shor", "strong")]["G"] for t in TOOLS}
assert (GS["qtest"], GS["QMutPy"]) == (490, 52)
SHN = PROF[("operator", "shor", "strong")][0]["test_n"] - 1          # calls on mutants (minus the one on the original)
NS = NOSHOR[2]
W("<p><b>Not visible in the table:</b></p><ol>")
W("<li>QMutPy is fastest on the operator tests only because of Shor. Shor takes %.1f of qtest&#39;s %.1f s: qtest "
  "generates %d Shor mutants and runs the test %d times on them, QMutPy generates %d; one test call on Shor costs %.0f ms in "
  "qtest&#39;s environment and %.0f ms in QMutPy&#39;s. Without Shor (strong / weak): qtest %.1f / %.1f s, Muskit %.1f / %.1f s, "
  "QMutPy %.1f / %.1f s.</li>"
  % (P["operator"]["D"][("qtest", "shor", "strong")]["T"], P["operator"]["TOT"][("qtest", "strong")]["T"], GS["qtest"], SHN,
     GS["QMutPy"], SHOR[("qtest", "operator", "strong")], SHOR[("QMutPy", "operator", "strong")],
     *[NS[(t, o)] for t in TOOLS for o in ORA["operator"]]))
bq, oq = QP[("behavioural", "weak")], QP[("operator", "weak")]
# survivors of the weak oracle = executed - killed in the qtest logs; qtest diagnoses one per twin group (twins copy verdict and diagnosis, plugin.py)
def _surv(folder, pat):
    n = 0
    for c in CIRCS:
        _p = op_update.op_txt(c, "weak") if folder == "operator_new" else os.path.join(os.path.dirname(XT), folder, "qtest", pat % c)
        t = open(_p, encoding="utf-8", errors="replace").read()
        n += int(re.search(r"Executed Mutants\s*:\s*(\d+)", t).group(1)) - int(re.search(r"Killed Mutants\s*:\s*(\d+)", t).group(1))
    return n
SVB, SVO = _surv("partA", "%s_weak.txt"), _surv("operator_new", None)      # operator: 2026-12-18 logs (1997 executed - 1263 killed)
assert (SVB, SVO) == (1169, 734) and bq["diag_n"] < SVB and oq["diag_n"] < SVO, (SVB, SVO, bq["diag_n"], oq["diag_n"])
W("<li>qtest&#39;s weak oracle is not faster than its strong oracle because qtest diagnoses its survivors. Behavioural: strong %.1f s in the test; "
  "weak %.1f s in the test + %.1f s diagnosing %d of its %d survivors (twins copy the diagnosis). Operator: weak oracle %.1f s diagnosing %d of its %d survivors.</li>"
  % (QP[("behavioural", "strong")]["test_s"], bq["test_s"], bq["diag_s"], bq["diag_n"], SVB, oq["diag_s"], oq["diag_n"], SVO))
W("<li>Test calls on Shor depend on the Qiskit version: one behavioural strong test call on Shor takes %.1f ms (qtest), "
  "%.1f ms (Muskit), %.1f ms (QMutPy); on the 8 other circuits %.1f&ndash;%.1f ms in all three.</li>"
  % (SHOR[("qtest", "behavioural", "strong")], SHOR[("Muskit", "behavioural", "strong")], SHOR[("QMutPy", "behavioural", "strong")],
     min(small), max(small)))
W("</ol>")
assert all(QP[("structural", o)]["test_n"] == QP[("structural", o)]["executed"] + len(CT["structural"]) for o in ORA["structural"])

CSS = """
@page { size: A4 portrait; margin: 13mm 13mm; }
body { font-family: 'Segoe UI', Arial, sans-serif; color: #222; font-size: 10pt; }
h2 { font-size: 14pt; margin: 0 0 6px; }
table { border-collapse: collapse; width: 100%; margin: 6px 0 2px; font-size: 8.6pt; }
table.small { font-size: 8.2pt; }
tr { break-inside: avoid; }
tr.top td { border-top: 2px solid #666; }
th { background: #eee; text-align: left; padding: 3px 5px; border: 1px solid #999; }
td { padding: 2px 5px; border: 1px solid #999; vertical-align: top; }
.note { font-size: 8.2pt; color: #444; margin: 2px 0 8px; }
ul { margin: 2px 0 4px 18px; padding: 0; } ol { margin: 2px 0 4px 18px; padding: 0; } li { margin: 3px 0; }
.q { margin: 4px 0; }
figure { margin: 6px 0 10px; text-align: center; break-inside: avoid; }
figure img { max-width: 100%; }
figcaption { font-size: 8.5pt; font-style: italic; color: #555; text-align: center; }
code { font-size: 8pt; background: #f3f3f3; padding: 0 2px; }
"""
html = '<!doctype html><html><head><meta charset="utf-8"><title>X.3 Time</title><style>%s</style></head><body>%s</body></html>' % (CSS, "\n".join(H))
hp = os.path.join(HERE, "x3_page.html")
open(hp, "w", encoding="utf-8").write(html)
pdf = os.path.join(HERE, "x3_page.pdf")
_before = os.path.getmtime(pdf) if os.path.exists(pdf) else 0
subprocess.run([r"C:\Program Files\Google\Chrome\Application\chrome.exe", "--headless", "--disable-gpu", "--no-pdf-header-footer",
                "--print-to-pdf=" + pdf, "file:///" + hp.replace("\\", "/").replace(" ", "%20")], check=True, timeout=120)
assert os.path.getmtime(pdf) > _before, "x3_page.pdf not rewritten: close it in the PDF viewer and run again"
for kind in KINDS:
    print(kind, P[kind]["TOT"])
print("qtest profile:", QP)
print("sessions max diff %.3f at %s" % (SESS, SESS_AT))
print("wrote", pdf)
