"""Muskit stage 2 (qtest env): run ONE structural test on each Muskit mutant of one circuit.
python muskit_judge_structural.py <circuit> <structural_loose|structural_exact>
Mutants are read from raw/muskit_raw/<circuit>.gen.json (QASM exported in the Muskit env by muskit_gen.py) and reloaded exactly as the
Part B judge does (qasm2.loads with LEGACY_CUSTOM_INSTRUCTIONS). The test is the same function qtest runs (as_tests.test_<c>_<v>).
Outcome per mutant, as in bench/run_muskit_bench.py (Part A): AssertionError -> killed; test passes -> survived; any other exception
(while loading or while testing) -> error (counted invalid). Errors are split into load_errors and test_errors and listed.
Writes raw/muskit_raw/<circuit>_<variant>.judge.json."""
import sys, os, json, time, importlib
HERE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "partA_structural"))   # x3 copy: points at the original partA_structural
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [ROOT, os.path.join(HERE, "pkg")]
from qiskit import qasm2
c, v = sys.argv[1], sys.argv[2]
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "raw")   # x3 copy: only this folder changed
g = json.load(open(os.path.join(R, c + ".gen.json")))
fn = getattr(importlib.import_module("as_tests.test_%s_%s" % (c, v)), "test_%s_%s" % (c, v))
t0 = time.time(); killed = surv = load_err = test_err = 0; kinds = {}; errs = []
for m in g["mutants"]:
    try:
        qc = qasm2.loads(m["qasm"], custom_instructions=qasm2.LEGACY_CUSTOM_INSTRUCTIONS)
    except Exception as e:
        load_err += 1; errs.append(dict(stage="load", cat=m["cat"], file=m["file"], err="%s: %s" % (type(e).__name__, str(e)[:160]))); continue
    try:
        fn(qc); surv += 1; verdict = "survived"
    except AssertionError:
        killed += 1; verdict = "killed"
    except Exception as e:
        test_err += 1; verdict = "error"; errs.append(dict(stage="test", cat=m["cat"], file=m["file"], err="%s: %s" % (type(e).__name__, str(e)[:160])))
    kinds.setdefault(m["cat"], {}).setdefault(verdict, 0); kinds[m["cat"]][verdict] += 1
res = dict(circuit=c, variant=v, mutants_exported=len(g["mutants"]), export_errors=len(g["errors"]), load_errors=load_err, test_errors=test_err,
           killed=killed, survived=surv, by_category=kinds, errors=errs[:50], export_error_samples=g["errors"][:20],
           gen_seconds=g["gen_seconds"], judge_seconds=round(time.time() - t0, 2), fatal=g.get("fatal"), n_gates=g.get("n_gates"))
json.dump(res, open(os.path.join(R, "%s_%s.judge.json" % (c, v)), "w"), indent=1)
print({k: res[k] for k in ("circuit", "variant", "mutants_exported", "export_errors", "load_errors", "test_errors", "killed", "survived")})
