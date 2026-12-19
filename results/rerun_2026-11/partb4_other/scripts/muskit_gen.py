"""Muskit stage 1 (Python 3.10 / Qiskit 0.39): generate mutants from benchmarks/muskit_src/<tag>.py and export every mutant circuit as QASM2.
python benchmarks/run_muskit_gen.py <tag>  -> results/raw/muskit/<tag>.gen.json"""
import sys, os, json, time, shutil, traceback
from pathlib import Path
ROOT = Path(r"C:/Users/MANEL1/Desktop/comparison (1)")
tag = sys.argv[1]
from Muskit import functionalities
src = Path(r"C:/Users/MANEL1/Desktop/comparison (1)/results/rerun_2026-11/partB4_other/muskit_src") / (tag + ".py")
work = Path(os.environ.get("MUSKIT_WORK", "/tmp/muskit_work")) / tag
if work.exists(): shutil.rmtree(work)
work.mkdir(parents=True)
t0 = time.time(); out = dict(tag=tag, mutants=[], errors=[])
try:
    n_qubits, circ_name, n_gates, qname, cname, gates = functionalities.getInfo(str(src))
    out.update(n_qubits=n_qubits, n_gates=n_gates)
    functionalities.createMutants(maxNum=9999999, operators=("Add", "Remove", "Replace"), types=("OneQubit", "ManyQubit"),
        gateIDs=(1,), locationIDs=(1,), originPath=str(src), savePath=str(work), all=True, phases=[0.0, 1.5707963267948966, 3.141592653589793, 4.71238898038469])
except Exception as e:
    out["fatal"] = "%s: %s" % (type(e).__name__, str(e)[:300]); out["trace"] = traceback.format_exc()[-800:]
out["gen_seconds"] = round(time.time() - t0, 2)
for cat in ("AddMutations", "RemoveMutations", "ReplaceMutations"):
    for p in sorted((work / cat).glob("*.py")) if (work / cat).exists() else []:
        try:
            ns = {}; exec(open(p).read(), ns); qc = ns["qc"]
            qc.data = [i for i in qc.data if i[0].name not in ("measure", "barrier")]
            out["mutants"].append(dict(cat=cat, file=p.name, qasm=qc.qasm()))
        except Exception as e:
            out["errors"].append(dict(cat=cat, file=p.name, err="%s: %s" % (type(e).__name__, str(e)[:120])))
os.makedirs(r"C:/Users/MANEL1/Desktop/comparison (1)/results/rerun_2026-11/partB4_other/raw/muskit_raw", exist_ok=True)
json.dump(out, open(r"%s/" % "C:/Users/MANEL1/Desktop/comparison (1)/results/rerun_2026-11/partB4_other/raw/muskit_raw" + tag + ".gen.json", "w"))
print(tag, "generated", len(out["mutants"]), "errors", len(out["errors"]), out.get("fatal", ""))
