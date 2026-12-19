"""Muskit env. Regenerate seed-0 insertion (Add) mutants exactly as muskit_paired.py, and record for each file
the inserted instruction: position, gate, qubits, angles. Usage: python step1_muskit.py <repo_root> <work> <out.json>"""
import sys, json, random, shutil
from pathlib import Path
root, work, out = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
sys.path.insert(0, str(root))
from Muskit import functionalities

def load(p):
    ns = {}; exec(open(str(p)).read(), ns); qc = ns["qc"]
    qc.data = [i for i in qc.data if i.operation.name not in ("measure", "barrier")]
    return qc

def sig(qc):
    return [(i.operation.name, tuple(qc.find_bit(q).index for q in i.qubits), tuple(float(x) for x in i.operation.params)) for i in qc.data]

res = {}
for name in ["bell", "qrng", "ghz", "dj", "grover", "qft", "param", "vqc", "shor"]:
    src = root / "bench" / "muskit_src" / (name + ".py")
    mdir = work / name
    shutil.rmtree(mdir, ignore_errors=True); mdir.mkdir(parents=True)
    random.seed(0)
    functionalities.createMutants(
        maxNum=9999999, operators=("Add", "Remove", "Replace"), types=("OneQubit", "ManyQubit"),
        gateIDs=(1,), locationIDs=(1,), originPath=str(src), savePath=str(mdir), all=True,
        phases=[0.0, 1.5707963267948966, 3.141592653589793, 4.71238898038469])
    orig = sig(load(src))
    for p in sorted((mdir / "AddMutations").glob("*.py")):
        try:
            m = sig(load(p))
        except Exception as exc:
            res[name + "/" + p.name] = None; continue
        assert len(m) == len(orig) + 1, p
        i = next((k for k in range(len(orig)) if m[k] != orig[k]), len(orig))
        assert m[:i] + m[i + 1:] == orig, p
        res[name + "/" + p.name] = dict(pos=i, gate=m[i][0], qubits=m[i][1], params=m[i][2])
json.dump(res, open(out, "w"), indent=0)
print("recorded", len(res), "None:", sum(v is None for v in res.values()))
