"""X.3 timing runs for the operator and structural test cases (the behavioural ones: run_x3_time.py).
For each circuit, kind of test case, tool and oracle it times two whole processes back to back:
  real - the same command as the runs behind the operator and structural tables,
  null - the same command with zero mutants (fixed cost):
           qtest : + -p x3_null_qtest (generate_all_mutants returns [])
           Muskit: muskit_null_run.py <the same script> (Muskit's createMutants made a no-op)
           QMutPy: mut.py with operator EXS only (0 mutants in the 9 circuit files; the test still runs on the original)
Commands (as in partA_operator/scripts/time_operator.py and partA_structural/scripts/run_as.py; QMutPy on Python 3.7 as in
partA_qmutpy_py37/time_qmutpy37.py):
  operator   qtest : pytest bench/qtest_tests/test_<c>_operator_<k>.py, qtest = _qtest_diagfix (copy of the qtest_src
                     working tree that made partA_operator/qtest_diagfix; its diff to bd1b6b8 is saved next to it)
             Muskit: partA_operator/scripts/muskit_operator_once.py <c> <k> <work>  (one process, generation seed 0)
             QMutPy: mut.py, unit test bench.qmutpy_tests.test_<c>_operator_<k>
  structural qtest : pytest partA_structural/pkg/as_tests/test_<c>_structural_<o>.py --qtest-json <x3 folder>, qtest = bd1b6b8
             Muskit: two processes, as in run_as.py: struct_muskit/muskit_gen_x3.py <c> (Muskit env), then
                     struct_muskit/muskit_judge_x3.py <c> structural_<o> (qtest env); time = the sum of the two.
                     The two scripts are copies of partA_structural/scripts/{muskit_gen,muskit_judge_structural}.py with
                     only their data folder changed, so the saved structural results are not touched. Not run on Shor
                     (its test fails on the unmutated circuit after Muskit's QASM export, see partA_structural/runs.jsonl).
             QMutPy: mut.py, unit test as_qmutpy_tests.test_<c>_structural_<o> (partA_structural/pkg on the path)
Every run is checked: real runs must reproduce the saved mutant counts, null runs must report 0 mutants.
The power source is read before every circuit (Win32_Battery.BatteryStatus, 2 = AC) and saved in each record.
Output: <outdir>/<tool>/<c>_<test>_<oracle>_<real|null>[.repN].txt, <outdir>/runs.jsonl, <outdir>/env.json
Usage: python run_x3_time_ops.py <outdir> [--smoke]   (--smoke: Bell only, 1 repetition, into the given folder)"""
import csv, datetime, json, os, re, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
R11 = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(R11, "..", ".."))
OUT = os.path.join(HERE, sys.argv[1])
SMOKE = "--smoke" in sys.argv
QBD, QDF = os.path.join(HERE, "_qtest_bd1b6b8"), os.path.join(HERE, "_qtest_diagfix")
PKG = os.path.join(R11, "partA_structural", "pkg")
SM = os.path.join(HERE, "struct_muskit")
WORK = os.path.join(HERE, "_work")
CIRCS = ["bell"] if SMOKE else ["bell", "qrng", "ghz", "dj", "grover", "qft", "param", "shor", "vqc"]
REPS = (1,) if SMOKE else (1, 2, 3)
TOOLS = ["qtest", "muskit", "qmutpy37"]
TESTS = {"operator": ("strong", "weak"), "structural": ("exact", "loose")}
PY = {t: os.path.join(ROOT, t, ".venv", "Scripts", "python.exe") for t in ("qtest", "muskit", "qmutpy37")}
MUT = os.path.join(ROOT, "qmutpy37", ".venv", "Scripts", "mut.py")
NULLM = os.path.join(HERE, "muskit_null_run.py")
OPM = os.path.join(R11, "partA_operator", "scripts", "muskit_operator_once.py")
base = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
ENV = {("operator", "qtest"): dict(base, PYTHONPATH=os.pathsep.join([QDF, HERE, ROOT])),
       ("operator", "muskit"): dict(base, PYTHONPATH=ROOT),
       ("operator", "qmutpy37"): dict(base, PYTHONPATH=ROOT),
       ("structural", "qtest"): dict(base, PYTHONPATH=os.pathsep.join([QBD, HERE, ROOT, PKG])),
       ("structural", "muskit"): dict(base, PYTHONPATH=os.pathsep.join([ROOT, PKG]), MUSKIT_WORK=os.path.join(WORK, "muskit_struct")),
       ("structural", "qmutpy37"): dict(base, PYTHONPATH=os.pathsep.join([ROOT, PKG]))}


def commands(test, tool, c, o, mode):
    """List of commands; the time of a run is the sum over its commands (Muskit structural: two)."""
    null = mode == "null"
    if tool == "qtest":
        f = ("bench/qtest_tests/test_%s_operator_%s.py" % (c, o) if test == "operator" else
             "results/rerun_2026-11/partA_structural/pkg/as_tests/test_%s_structural_%s.py" % (c, o))
        cmd = [PY["qtest"], "-m", "pytest", f, "-p", "no:cacheprovider", "-q"]
        if test == "structural":
            cmd += ["--qtest-json", os.path.join(WORK, "qtest_json", "%s_%s.json" % (c, o))]
        return [cmd + (["-p", "x3_null_qtest"] if null else [])]
    if tool == "qmutpy37":
        mod = ("bench.qmutpy_tests.test_%s_operator_%s" % (c, o) if test == "operator" else
               "as_qmutpy_tests.test_%s_structural_%s" % (c, o))
        return [[PY["qmutpy37"], MUT, "--target", "bench.circuits_src." + c, "--unit-test", mod, "--operator"]
                + (["EXS"] if null else ["QGD", "QGI", "QGR", "QMD", "QMI"]) + ["--show-mutants"]]
    pre = [PY["muskit"], NULLM] if null else [PY["muskit"]]
    if test == "operator":
        return [pre + [OPM, c, o, os.path.join(WORK, "muskit_op")]]
    return [pre + [os.path.join(SM, "muskit_gen_x3.py"), c],
            [PY["qtest"], os.path.join(SM, "muskit_judge_x3.py"), c, "structural_" + o]]


def counts(tool, test, text):
    def g(p):
        m = re.search(p, text, re.M)
        return int(m.group(1)) if m else None
    if tool == "qtest":
        return dict(generated=g(r"Total Generated\s*:\s*(\d+)"), filtered=g(r"Filtered Out \(Pre-Oracle\)\s*:\s*(\d+)"),
                    executed=g(r"Executed Mutants\s*:\s*(\d+)"), killed=g(r"Killed Mutants\s*:\s*(\d+)"))
    if tool == "qmutpy37":
        inner = re.search(r"Mutation score \[([\d.]+) s\]", text)
        return dict(generated=g(r"^   - all: (\d+)"), incompetent=g(r"^   - incompetent: (\d+)"),
                    inner_s=float(inner.group(1)) if inner else None)
    if test == "operator":
        return dict(generated=g(r"generated=(\d+)"), killed=g(r"killed=(\d+)"), errored=g(r"errored=(\d+)"))
    exported, exp_err = g(r"generated (\d+) errors"), g(r"generated \d+ errors (\d+)")
    return dict(generated=None if exported is None else exported + exp_err, export_errors=exp_err,
                killed=g(r"'killed': (\d+)"))


MKOP = list(csv.DictReader(open(os.path.join(R11, "partA_operator", "muskit", "muskit_operator_seed0.csv"))))


def expected(test, tool, c, o):
    """Saved counts the real run must reproduce (fields that do not depend on random choices)."""
    def read(p):
        return open(p, encoding="utf-8", errors="replace").read()
    if tool == "qtest":
        p = (os.path.join(R11, "partA_operator", "qtest_diagfix", "%s_operator_%s.txt" % (c, o)) if test == "operator" else
             os.path.join(R11, "partA_structural", "qtest", "%s_structural_%s.txt" % (c, o)))
        return counts(tool, test, read(p))
    if tool == "qmutpy37":
        p = os.path.join(R11, "partA_qmutpy_py37", test, "%s_%s_%s.txt" % (c, test, o))
        s = counts(tool, test, read(p))
        return dict(generated=s["generated"], incompetent=s["incompetent"])
    if test == "operator":       # generation seed 0: counts and kills are fixed
        rows = [r for r in MKOP if r["circuit"] == c]
        return dict(generated=len(rows), killed=sum(r[o] == "killed" for r in rows),
                    errored=sum(r[o] not in ("killed", "survived") for r in rows))
    j = json.load(open(os.path.join(R11, "partA_structural", "muskit", "%s_structural_%s.judge.json" % (c, o))))
    return dict(generated=j["mutants_exported"] + j["export_errors"], export_errors=j["export_errors"])


def env_record():
    def sh(cmd):
        try:
            return subprocess.run(cmd, capture_output=True, text=True, timeout=60).stdout.strip()
        except Exception as e:
            return repr(e)
    return dict(when=datetime.datetime.now().isoformat(timespec="seconds"),
                power_plan=sh(["powercfg", "/getactivescheme"]),
                battery=sh(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Battery).BatteryStatus"]),
                cpu=sh(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Processor).Name"]),
                comparison_head=sh(["git", "-C", ROOT, "rev-parse", "HEAD"]))


def main():
    for t in TOOLS:
        os.makedirs(os.path.join(OUT, t), exist_ok=True)
    for d in ("qtest_json", "muskit_op", "muskit_struct"):
        os.makedirs(os.path.join(WORK, d), exist_ok=True)
    open(os.path.join(OUT, "env.json"), "a").write(json.dumps(env_record()) + "\n")
    log = os.path.join(OUT, "runs.jsonl")
    bad = []
    for rep in REPS:
        for c in CIRCS:
            power = env_record()["battery"]          # 2 = on AC power; checked before every circuit, outside the timing
            if power != "2":
                bad.append(dict(rep=rep, circuit=c, battery=power))
                print("NOT ON AC POWER before", rep, c, power, flush=True)
            for test, oracles in TESTS.items():
                for tool in TOOLS:
                    if tool == "muskit" and test == "structural" and c == "shor":
                        continue
                    for o in oracles:
                        exp = expected(test, tool, c, o)
                        for mode in ("real", "null"):
                            fn = "%s_%s_%s_%s%s.txt" % (c, test, o, mode, "" if rep == 1 else ".rep%d" % rep)
                            p = os.path.join(OUT, tool, fn)
                            if tool == "muskit" and test == "structural":
                                gj = os.path.join(SM, "raw", c + ".gen.json")
                                if os.path.exists(gj):
                                    os.remove(gj)
                            secs, rcs = 0.0, []
                            with open(p, "wb") as f:
                                for cmd in commands(test, tool, c, o, mode):
                                    t0 = time.perf_counter()
                                    rcs.append(subprocess.run(cmd, cwd=ROOT, env=ENV[(test, tool)], stdout=f,
                                                              stderr=subprocess.STDOUT, timeout=1800).returncode)
                                    secs += time.perf_counter() - t0
                            got = counts(tool, test, open(p, encoding="utf-8", errors="replace").read())
                            want = exp if mode == "real" else {"generated": 0}
                            if tool == "qtest" and mode == "real":
                                want = {k: exp[k] for k in ("generated", "filtered", "executed", "killed")}
                            ok = all(r == 0 for r in rcs) and all(got.get(k) == v for k, v in want.items())
                            rec = dict(tool=tool, test=test, circuit=c, oracle=o, mode=mode, rep=rep, rc=rcs, battery=power,
                                       seconds=round(secs, 3), counts=got, expected=want, ok=ok,
                                       file=os.path.relpath(p, ROOT).replace("\\", "/"))
                            open(log, "a").write(json.dumps(rec) + "\n")
                            print(rec, flush=True)
                            if not ok:
                                bad.append(rec)
    print("CHECK FAILURES:", len(bad))
    for r in bad:
        print(r)


main()
