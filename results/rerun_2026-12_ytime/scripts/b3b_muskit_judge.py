"""Muskit stage 2 (qtest env): run the SAME benchmark test on each Muskit mutant. python benchmarks/run_muskit_judge.py <tag>"""
import sys, os, json, time, importlib
sys.path.insert(0, r"C:/Users/MANEL1/Desktop/comparison (1)")
from qiskit import qasm2
tag = sys.argv[1]; R = r"C:/Users/MANEL1/Desktop/comparison (1)/results/rerun_2026-12_ytime/work/raw_b3b"
g = json.load(open(f"{R}/{tag}.gen.json"))
spec = json.load(open(r"C:/Users/MANEL1/Desktop/comparison (1)/results/rerun_2026-11/partB3b/tool_subset_meta.json"))[tag]
mod = importlib.import_module("tests.benchmarks." + spec["testmod"]); fn = getattr(mod, spec["testmod"])
orig = mod.circ.__wrapped__() if hasattr(mod.circ, "__wrapped__") else mod.circ.__pytest_wrapped__.obj()
t0 = time.time(); killed = surv = err = 0; kinds = {}
for m in g["mutants"]:
    try: qc = qasm2.loads(m["qasm"], custom_instructions=qasm2.LEGACY_CUSTOM_INSTRUCTIONS)
    except Exception as e: err += 1; continue
    try: fn(qc); surv += 1; v = "survived"
    except BaseException: killed += 1; v = "killed"
    kinds.setdefault(m["cat"], {}).setdefault(v, 0); kinds[m["cat"]][v] += 1
res = dict(tag=tag, generated=len(g["mutants"]), export_errors=len(g["errors"]), load_errors=err, killed=killed, survived=surv, by_category=kinds,
           gen_seconds=g["gen_seconds"], judge_seconds=round(time.time() - t0, 2), fatal=g.get("fatal"), n_gates=g.get("n_gates"))
json.dump(res, open(f"{R}/{tag}.judge.json", "w"), indent=1); print(res)
