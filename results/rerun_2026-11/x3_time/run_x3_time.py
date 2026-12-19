"""X.3 timing runs. For each of the 9 circuits, each tool (qtest, Muskit, QMutPy on Python 3.7) and each oracle
(strong, weak), it times two whole processes back to back:
  real  - the same command as the Part A runs (bench/run_tool.py; QMutPy as time_qmutpy37.py),
  null  - the same command with zero mutants (fixed cost: start-up, imports, loading the circuit, the tool's own
          set-up; qtest and QMutPy also run the developer test once on the original circuit, as in the real run):
            qtest : same pytest command + -p x3_null_qtest (generate_all_mutants returns [])
            Muskit: muskit_null.py (bench/run_muskit_bench.py with Muskit's createMutants made a no-op)
            QMutPy: mut.py with operator EXS only (exception swallowing; the 9 circuit files have no try/except,
                    so it makes 0 mutants; MutPy still imports the target and runs the test on the original).
Order: rep 1..3, then circuit, then tool, then oracle, real then null, so real and null runs share machine state.
qtest is imported from a clean export of qtest_src commit bd1b6b8 (the commit of the November Part A runs).
Every run is checked: real runs must reproduce the November mutant counts, null runs must report 0 mutants.
Output: x3_time/runs/<tool>/<circuit>_<oracle>_<real|null>[.repN].txt and x3_time/runs/runs.jsonl
Usage: python run_x3_time.py [outdir]   (any Python; default outdir runs; appends to runs.jsonl, so delete it first for a fresh set)"""
import json, os, re, subprocess, sys, time, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
R11 = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(R11, "..", ".."))
OUT = os.path.join(HERE, sys.argv[1] if len(sys.argv) > 1 else "runs")   # second session: python run_x3_time.py runs_s2
QEXP = os.path.join(HERE, "_qtest_bd1b6b8")
CIRCS = ["bell", "qrng", "ghz", "dj", "grover", "qft", "param", "shor", "vqc"]
TOOLS = ["qtest", "muskit", "qmutpy37"]
KINDS = ["strong", "weak"]
PY = {"qtest": os.path.join(ROOT, "qtest", ".venv", "Scripts", "python.exe"),
      "muskit": os.path.join(ROOT, "muskit", ".venv", "Scripts", "python.exe"),
      "qmutpy37": os.path.join(ROOT, "qmutpy37", ".venv", "Scripts", "python.exe")}
MUT = os.path.join(ROOT, "qmutpy37", ".venv", "Scripts", "mut.py")


def command(tool, c, k, mode):
    if tool == "qtest":
        cmd = [PY[tool], "-m", "pytest", "bench/qtest_tests/test_%s_%s.py" % (c, k), "-p", "no:cacheprovider", "-q"]
        return cmd + (["-p", "x3_null_qtest"] if mode == "null" else [])
    if tool == "muskit":
        script = "bench/run_muskit_bench.py" if mode == "real" else os.path.join(HERE, "muskit_null.py")
        return [PY[tool], script, c, k]
    ops = ["QGD", "QGI", "QGR", "QMD", "QMI"] if mode == "real" else ["EXS"]
    return [PY[tool], MUT, "--target", "bench.circuits_src." + c, "--unit-test", "bench.qmutpy_tests.test_%s_%s" % (c, k),
            "--operator"] + ops + ["--show-mutants"]


def counts(tool, text):
    """Mutant counts printed by the tool; None where a field is missing."""
    def g(p):
        m = re.search(p, text, re.M)
        return int(m.group(1)) if m else None
    if tool == "qtest":
        return dict(generated=g(r"Total Generated\s*:\s*(\d+)"), filtered=g(r"Filtered Out \(Pre-Oracle\)\s*:\s*(\d+)"),
                    executed=g(r"Executed Mutants\s*:\s*(\d+)"), killed=g(r"Killed Mutants\s*:\s*(\d+)"))
    if tool == "muskit":
        return dict(generated=g(r"^  Generated : (\d+)"), errored=g(r"^  Errored   : (\d+)"))
    inner = re.search(r"Mutation score \[([\d.]+) s\]", text)
    return dict(generated=g(r"^   - all: (\d+)"), incompetent=g(r"^   - incompetent: (\d+)"),
                inner_s=float(inner.group(1)) if inner else None)


def november(tool, c, k):
    """Counts of the November runs that the real runs must reproduce (deterministic fields only)."""
    if tool == "qtest":
        p = os.path.join(R11, "partA", "qtest", "%s_%s.txt" % (c, k))
    elif tool == "muskit":
        p = os.path.join(R11, "partA", "muskit", "%s_%s.txt" % (c, k))
    else:
        p = os.path.join(R11, "partA_qmutpy_py37", "%s_%s.txt" % (c, k))
    s = counts(tool, open(p, encoding="utf-8", errors="replace").read())
    keep = {"qtest": ("generated", "filtered", "executed", "killed"), "muskit": ("generated", "errored"),
            "qmutpy37": ("generated", "incompetent")}[tool]
    return {f: s[f] for f in keep}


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
                qtest_src=QEXP + " (git archive of qtest_src bd1b6b8)",
                comparison_head=sh(["git", "-C", ROOT, "rev-parse", "HEAD"]))


def main():
    if not os.path.isdir(os.path.join(QEXP, "qtest")):
        os.makedirs(QEXP, exist_ok=True)
        arc = subprocess.run(["git", "-C", os.path.join(ROOT, "qtest_src"), "archive", "bd1b6b8", "qtest"], capture_output=True, check=True)
        subprocess.run(["tar", "-x", "-C", QEXP], input=arc.stdout, check=True)
    log = os.path.join(OUT, "runs.jsonl")
    for t in TOOLS:
        os.makedirs(os.path.join(OUT, t), exist_ok=True)
    open(os.path.join(OUT, "env.json"), "a").write(json.dumps(env_record()) + "\n")
    base = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    env = {"qtest": dict(base, PYTHONPATH=os.pathsep.join([QEXP, HERE, ROOT])),
           "muskit": dict(base, PYTHONPATH=ROOT), "qmutpy37": dict(base, PYTHONPATH=ROOT)}
    bad = []
    for rep in (1, 2, 3):
        for c in CIRCS:
            for tool in TOOLS:
                for k in KINDS:
                    for mode in ("real", "null"):
                        fn = "%s_%s_%s%s.txt" % (c, k, mode, "" if rep == 1 else ".rep%d" % rep)
                        p = os.path.join(OUT, tool, fn)
                        t0 = time.perf_counter()
                        with open(p, "wb") as f:
                            rc = subprocess.run(command(tool, c, k, mode), cwd=ROOT, env=env[tool], stdout=f,
                                                stderr=subprocess.STDOUT, timeout=1800).returncode
                        secs = time.perf_counter() - t0
                        got = counts(tool, open(p, encoding="utf-8", errors="replace").read())
                        expect = november(tool, c, k) if mode == "real" else {"generated": 0}
                        ok = rc == 0 and all(got.get(f) == v for f, v in expect.items())
                        rec = dict(tool=tool, circuit=c, oracle=k, mode=mode, rep=rep, rc=rc, seconds=round(secs, 3),
                                   counts=got, expected=expect, ok=ok, file=os.path.relpath(p, ROOT).replace("\\", "/"))
                        open(log, "a").write(json.dumps(rec) + "\n")
                        print(rec, flush=True)
                        if not ok:
                            bad.append(rec)
    print("CHECK FAILURES:", len(bad))
    for r in bad:
        print(r)


main()
