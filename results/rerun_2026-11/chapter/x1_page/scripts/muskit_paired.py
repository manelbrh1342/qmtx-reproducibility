"""Muskit, paired: generate each circuit's mutants ONCE (fixed seed) and judge every
mutant with both the weak and the strong oracle. Same generation options and loader as
bench/run_muskit_bench.py. Usage: python muskit_paired.py <repo_root> <work_dir> <out.csv> <seed>"""
import sys, csv, random, shutil
from pathlib import Path
root, work, out, seed = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], int(sys.argv[4])
sys.path.insert(0, str(root))
from bench import common
from Muskit import functionalities

rows = []
for name in ["bell", "qrng", "ghz", "dj", "grover", "qft", "param", "vqc", "shor"]:
    src = root / "bench" / "muskit_src" / (name + ".py")
    mdir = work / name
    shutil.rmtree(mdir, ignore_errors=True); mdir.mkdir(parents=True)
    random.seed(seed)
    functionalities.createMutants(
        maxNum=9999999, operators=("Add", "Remove", "Replace"), types=("OneQubit", "ManyQubit"),
        gateIDs=(1,), locationIDs=(1,), originPath=str(src), savePath=str(mdir), all=True,
        phases=[0.0, 1.5707963267948966, 3.141592653589793, 4.71238898038469])
    for cat in ("Add", "Remove", "Replace"):
        for p in sorted((mdir / (cat + "Mutations")).glob("*.py")):
            row = dict(circuit=name, cat=cat, file=p.name)
            try:
                ns = {}
                exec(open(str(p)).read(), ns)
                qc = ns["qc"]
                qc.data = [i for i in qc.data if i.operation.name not in ("measure", "barrier")]
            except Exception as exc:
                row.update(weak="error", strong="error", detail=repr(exc)[:100]); rows.append(row); continue
            for kind in ("weak", "strong"):
                try:
                    common.check(name, kind, qc); row[kind] = "survived"
                except AssertionError:
                    row[kind] = "killed"
            rows.append(row)
with open(out, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=["circuit", "cat", "file", "weak", "strong", "detail"])
    w.writeheader(); w.writerows(rows)
