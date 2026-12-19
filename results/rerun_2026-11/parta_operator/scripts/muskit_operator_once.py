"""Muskit, one operator-test run in one process (for timing): generate the circuit's mutants with seed 0 (the generation
in muskit_operator_seed0.csv) and judge each with one operator oracle. Same generation options and loader as
bench/run_muskit_bench.py, with bench.common.check_operator instead of bench.common.check.
Usage (Muskit env, from the repo root): python muskit_operator_once.py <circuit> <weak|strong> <work_dir>"""
import random, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
name, kind, work = sys.argv[1], sys.argv[2], Path(sys.argv[3])
from bench import common  # noqa: E402
from Muskit import functionalities  # noqa: E402

src = ROOT / "bench" / "muskit_src" / (name + ".py")
mdir = work / name
shutil.rmtree(mdir, ignore_errors=True); mdir.mkdir(parents=True)
random.seed(0)
functionalities.createMutants(
    maxNum=9999999, operators=("Add", "Remove", "Replace"), types=("OneQubit", "ManyQubit"),
    gateIDs=(1,), locationIDs=(1,), originPath=str(src), savePath=str(mdir), all=True,
    phases=[0.0, 1.5707963267948966, 3.141592653589793, 4.71238898038469])
files = [p for cat in ("Add", "Remove", "Replace") for p in sorted((mdir / (cat + "Mutations")).glob("*.py"))]
killed = survived = errors = 0
for p in files:
    try:
        ns = {}
        exec(open(str(p)).read(), ns)
        qc = ns["qc"]
        qc.data = [i for i in qc.data if i.operation.name not in ("measure", "barrier")]
    except Exception:
        errors += 1
        continue
    try:
        common.check_operator(name, kind, qc)
        survived += 1
    except AssertionError:
        killed += 1
    except Exception:
        errors += 1
print("[Muskit operator] circuit=%s oracle=%s generated=%d killed=%d survived=%d errored=%d"
      % (name, kind, len(files), killed, survived, errors))
shutil.rmtree(mdir, ignore_errors=True)
