"""Muskit harness (Muskit generates the mutants, the shared developer test judges them).
Usage: python bench/run_muskit_bench.py <circuit> <weak|strong>
Generation options are the same as in the first comparison (all operators, all=True)."""
import sys, os, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
name, kind = sys.argv[1], sys.argv[2]
from bench import common  # noqa: E402
from Muskit import functionalities  # noqa: E402

src = ROOT / "bench" / "muskit_src" / (name + ".py")
mdir = ROOT / "muskit" / "mutants" / name
if mdir.exists():
    shutil.rmtree(mdir)
mdir.mkdir(parents=True)
n_qubits, circ_name, n_gates, qname, cname, gates = functionalities.getInfo(str(src))
print("[Muskit] circuit=%s  n_qubits=%s  n_gates=%s" % (name, n_qubits, n_gates), flush=True)
functionalities.createMutants(
    maxNum=9999999, operators=("Add", "Remove", "Replace"), types=("OneQubit", "ManyQubit"),
    gateIDs=(1,), locationIDs=(1,), originPath=str(src), savePath=str(mdir), all=True,
    phases=[0.0, 1.5707963267948966, 3.141592653589793, 4.71238898038469])


def collect(d):
    return sorted(d.glob("*.py")) if d.exists() else []


files = ([("Add", f) for f in collect(mdir / "AddMutations")] + [("Remove", f) for f in collect(mdir / "RemoveMutations")]
         + [("Replace", f) for f in collect(mdir / "ReplaceMutations")])
print("[Muskit] generated %d mutants (Add=%d, Remove=%d, Replace=%d)" % (
    len(files), len(collect(mdir / "AddMutations")), len(collect(mdir / "RemoveMutations")),
    len(collect(mdir / "ReplaceMutations"))), flush=True)


def load(path):
    ns = {}
    exec(open(str(path)).read(), ns)
    qc = ns["qc"]
    qc.data = [i for i in qc.data if (i.operation.name if hasattr(i, "operation") else i[0].name) not in ("measure", "barrier")]
    return qc


killed = survived = 0
errors = []
for cat, p in files:
    try:
        qc = load(p)
        try:
            common.check(name, kind, qc)
            survived += 1
        except AssertionError:
            killed += 1
    except Exception as exc:
        errors.append((cat, p.name, repr(exc)))
print("\n[Muskit] circuit=%s  test=%s" % (name, kind))
print("  Generated : %d" % len(files))
print("  Killed    : %d" % killed)
print("  Survived  : %d" % survived)
print("  Errored   : %d" % len(errors))
for cat, n, e in errors[:10]:
    print("  - [%s] %s: %s" % (cat, n, e))
if len(errors) > 10:
    print("  ... and %d more errors" % (len(errors) - 10))
shutil.rmtree(mdir, ignore_errors=True)
