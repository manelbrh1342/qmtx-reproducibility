"""qmutpy37 env (Python 3.7). Rebuild QMutPy's executed insertion mutants (QGI) of the behavioural and operator runs from
MutPy's diffs (as partA_qmutpy_py37/classify_kills.py does) and record, for each, the inserted instructions: their
position in the circuit's instruction list, gate, qubits, angles, matrix (so step 4 does not depend on gate names of this Qiskit version). The rebuilt circuit minus these instructions must equal
the original circuit. Usage: python step3_qmutpy.py <repo_root> <out.json>"""
import csv, json, re, sys
from qiskit.quantum_info import Operator
from pathlib import Path
root, out = Path(sys.argv[1]), sys.argv[2]
sys.path.insert(0, str(root))
Q = root / "results" / "rerun_2026-11" / "partA_qmutpy_py37"
CIRCS = ["bell", "qrng", "ghz", "dj", "grover", "qft", "param", "shor", "vqc"]
FILE = {"behavioural": lambda c: Q / ("%s_strong.txt" % c), "operator": lambda c: Q / "operator" / ("%s_operator_strong.txt" % c)}
hdr = re.compile(r"^\s+- \[#\s*(\d+)\] (\w+) ")
diffl = re.compile(r"^([-+ ])\s*(\d+): ?(.*)$")


def rebuild(src, diff):
    minus = {n for s, n, _ in diff if s == "-"}
    lines = [l for i, l in enumerate(src, 1) if i not in minus]
    for s, n, t in sorted((d for d in diff if d[0] == "+"), key=lambda d: d[1]):
        lines.insert(n - 1, t)
    return lines


def sig(qc):
    return [(i.operation.name, [qc.find_bit(q).index for q in i.qubits], [float(x) for x in i.operation.params]) for i in qc.data]


def build(lines):
    ns = {"__name__": "mut"}
    exec(compile("\n".join(lines), "mut", "exec"), ns)
    return ns["build"]()


res = []
for suite in ("behavioural", "operator"):
    paired = {(r["circuit"], r["mutant"]): r for r in csv.DictReader(open(str(Q / ("%s_paired.csv" % suite))))}
    for c in CIRCS:
        src = (root / "bench" / "circuits_src" / (c + ".py")).read_text().splitlines()
        orig = sig(build(src))
        cur = None
        blocks = []
        for line in FILE[suite](c).read_text(encoding="utf-8", errors="replace").splitlines():
            m = hdr.match(line)
            if m:
                cur = dict(n=m.group(1), op=m.group(2), diff=[]); blocks.append(cur); continue
            m = diffl.match(line)
            if m and cur is not None:
                cur["diff"].append((m.group(1), int(m.group(2)), m.group(3)))
        for b in blocks:
            r = paired[(c, b["n"])]
            if b["op"] != "QGI" or r["strong"] not in ("killed", "survived"):
                continue
            s = sig(build(rebuild(src, b["diff"])))
            k = len(s) - len(orig)
            pos = next(i for i in range(len(s)) if i >= len(orig) or s[i] != orig[i])
            assert k > 0 and s[:pos] + s[pos + k:] == orig, (suite, c, b["n"])
            qc = build(rebuild(src, b["diff"]))
            mats = [[[[z.real, z.imag] for z in row] for row in Operator(i.operation).data] for i in qc.data[pos:pos + k]]
            res.append(dict(suite=suite, circuit=c, mutant=b["n"], pos=pos, inserted=s[pos:pos + k], matrices=mats,
                            strong=r["strong"], weak=r["weak"]))
json.dump(res, open(out, "w"), indent=0)
from collections import Counter
print(len(res), Counter(r["suite"] for r in res), Counter(len(r["inserted"]) for r in res))
