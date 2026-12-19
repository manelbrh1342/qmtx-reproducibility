"""Part A structural driver: qtest, Muskit and QMutPy on the 9 Part A small circuits with two structural tests.
Mirrors bench/run_tool.py (same commands, Windows .venv interpreters, 3 back-to-back repetitions, strictly sequential, a timeout ends the
repetitions of that cell) and the partB4_other template (Muskit generation in the Muskit env, judging of the QASM-exported mutants in the
qtest env). Cap: 900 s per process. New file; no existing file is edited; writes only under partA_structural.
  python run_as.py prep                    -> script copy, test files, checks (check/, checks.jsonl)
  python run_as.py run <qtest|muskit|qmutpy>
"""
import sys, os, json, time, subprocess, shutil

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))           # partA_structural
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)
from bench.spec import SMALL_ORDER                                           # bell qrng ghz dj grover qft param vqc shor
SC, PKG, RAW, CHK = (os.path.join(HERE, s) for s in ("scripts", "pkg", "raw", "check"))
PYQ, PYM, PYS = [os.path.join(ROOT, t, ".venv", "Scripts", "python.exe") for t in ("qtest", "muskit", "qmutpy")]
VARIANTS = ("structural_loose", "structural_exact")
REPS = 3
CAP = 900
# run_tool.run_once env (PYTHONIOENCODING, PYTHONPATH, PYTHONUTF8) + partA_structural/pkg on PYTHONPATH (test packages live there)
ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONPATH=ROOT + os.pathsep + PKG,
           MUSKIT_WORK=os.path.join(HERE, "work", "muskit_work"))
REL = lambda p: os.path.relpath(p, ROOT).replace("\\", "/")


def run(cmd, log, timeout=CAP, env=ENV):                     # identical to run_tool.run_once / run_B.run
    t0 = time.perf_counter()
    with open(log, "wb") as f:
        p = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=f, stderr=subprocess.STDOUT)
        try:
            rc = p.wait(timeout=timeout)
            st = "finished" if rc == 0 else "crashed"
        except subprocess.TimeoutExpired:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
            p.wait()
            rc, st = None, "timeout"
    return st, rc, round(time.perf_counter() - t0, 3)


def append(name, rec):
    with open(os.path.join(HERE, name), "a") as f:
        f.write(json.dumps(rec) + "\n")
    print(json.dumps(rec)[:240], flush=True)


def done():
    p = os.path.join(HERE, "runs.jsonl")
    return {r["key"] for r in map(json.loads, open(p))} if os.path.exists(p) else set()


def make_scripts():
    """Copy partB/scripts/muskit_gen.py with only the input folder (bench/muskit_src, the Part A Muskit inputs) and the output folder replaced."""
    t = open(os.path.join(ROOT, "results", "rerun_2026-11", "partB", "scripts", "muskit_gen.py"), encoding="utf-8").read()
    h = HERE.replace("\\", "/")
    for a, b in [('src = ROOT / "benchmarks" / "muskit_src" / (tag + ".py")', 'src = ROOT / "bench" / "muskit_src" / (tag + ".py")'),
                 ("results/rerun_2026-11/partB/b1/muskit_raw", "results/rerun_2026-11/partA_structural/raw/muskit_raw")]:
        assert a in t, a
        t = t.replace(a, b)
    open(os.path.join(SC, "muskit_gen.py"), "w", encoding="utf-8").write(t)


def prep():
    make_scripts()
    for name, cmd in [("emit", [PYQ, os.path.join(SC, "emit_structural_tests.py")]),
                      ("orig_qtest", [PYQ, os.path.join(SC, "check_orig.py"), "qtest"]),
                      ("orig_muskit_export", [PYM, os.path.join(SC, "check_orig.py"), "muskit_export"]),
                      ("orig_muskit_judge", [PYQ, os.path.join(SC, "check_orig.py"), "muskit_judge"])]:
        st, rc, secs = run(cmd, os.path.join(CHK, name + ".log"))
        append("checks.jsonl", dict(key=name, status=st, rc=rc, seconds=secs, cmd=cmd))
    oq = json.load(open(os.path.join(CHK, "orig_qtest.json")))
    om = json.load(open(os.path.join(CHK, "orig_muskit_judge.json")))
    for c in SMALL_ORDER:
        for v in VARIANTS:
            k = "%s|%s" % (c, v)
            r = oq[k]
            append("checks.jsonl", dict(key="orig_qtest|" + k, circuit=c, variant=v, test_on_original=r["test_on_original"], error=r.get("error"),
                                        detected_kind=r["detected_kind"], evidence=r["evidence"], kind_source=r["kind_source"],
                                        file="results/rerun_2026-11/partA_structural/pkg/as_tests/test_%s_%s.py" % (c, v)))
            r = om[k]
            append("checks.jsonl", dict(key="orig_muskit|" + k, circuit=c, variant=v, test_on_original=r["test_on_original"], error=r.get("error"),
                                        round_trip_diff=r.get("round_trip_diff")))
            # QMutPy: the unmutated wrapper test, same interpreter and PYTHONPATH as mut.py
            st, rc, secs = run([PYS, "-m", "unittest", "-v", "as_qmutpy_tests.test_%s_%s" % (c, v)], os.path.join(CHK, "orig_qmutpy_%s_%s.log" % (c, v)))
            append("checks.jsonl", dict(key="orig_qmutpy|" + k, circuit=c, variant=v, status=st, rc=rc, seconds=secs,
                                        test_on_original="passed" if rc == 0 else "FAILED"))


def gate(tool, c, v):
    """None if the cell may run, else the reason it is NOT RUN."""
    recs = [json.loads(l) for l in open(os.path.join(HERE, "checks.jsonl"))]
    o = [r for r in recs if r["key"] == "orig_%s|%s|%s" % (tool, c, v)][-1]
    if o["test_on_original"] == "passed":
        return None
    if tool == "muskit":
        return "test does not pass on the unmutated circuit after QASM export (Muskit env) and reload (qtest env): %s; round-trip diff: %s" % (
            o.get("error"), json.dumps(o.get("round_trip_diff")))
    if tool == "qtest":
        return "test does not pass on the unmutated circuit in the qtest env: %s" % o.get("error")
    return "test does not pass on the unmutated circuit in the QMutPy env (rc=%s, see check/orig_qmutpy_%s_%s.log)" % (o.get("rc"), c, v)


def cell_run(tool, c, v, rep):
    out = os.path.join(HERE, tool)
    fn = "%s_%s.txt" % (c, v) if rep == 1 else "%s_%s.rep%d.txt" % (c, v, rep)   # run_tool.py file naming
    if tool == "qtest":
        js = os.path.join(RAW, "qtest", fn.replace(".txt", ".json"))
        cmd = [PYQ, "-m", "pytest", "results/rerun_2026-11/partA_structural/pkg/as_tests/test_%s_%s.py" % (c, v), "-p", "no:cacheprovider", "-q",
               "--qtest-json", js]
        st, rc, secs = run(cmd, os.path.join(out, fn))
        return dict(status=st, rc=rc, seconds=secs, file=REL(os.path.join(out, fn)), json=REL(js), cmd=cmd)
    if tool == "qmutpy":
        cmd = [PYS, os.path.join("qmutpy", ".venv", "Scripts", "mut.py"), "--target", "bench.circuits_src." + c,
               "--unit-test", "as_qmutpy_tests.test_%s_%s" % (c, v), "--operator", "QGD", "QGI", "QGR", "QMD", "QMI", "--show-mutants"]
        st, rc, secs = run(cmd, os.path.join(out, fn))
        return dict(status=st, rc=rc, seconds=secs, file=REL(os.path.join(out, fn)), cmd=cmd)
    # muskit: generation (Muskit env) then judging (qtest env), as in partB4_other
    mr = os.path.join(RAW, "muskit_raw")
    os.makedirs(mr, exist_ok=True)
    base = fn[:-4]
    gj = os.path.join(mr, c + ".gen.json")
    if os.path.exists(gj):
        os.remove(gj)
    s1, r1, t1 = run([PYM, os.path.join(SC, "muskit_gen.py"), c], os.path.join(out, base + ".gen.log"))
    rec = dict(gen_status=s1, gen_rc=r1, gen_seconds=t1)
    s2 = r2 = t2 = None
    if os.path.exists(gj):
        shutil.copy(gj, os.path.join(out, base + ".gen.json"))
        jp = os.path.join(mr, "%s_%s.judge.json" % (c, v))
        if os.path.exists(jp):
            os.remove(jp)
        s2, r2, t2 = run([PYQ, os.path.join(SC, "muskit_judge_structural.py"), c, v], os.path.join(out, base + ".judge.log"))
        if os.path.exists(jp):
            shutil.copy(jp, os.path.join(out, base + ".judge.json"))
        os.remove(gj)
    rec.update(judge_status=s2, judge_rc=r2, judge_seconds=t2, seconds=round(t1 + (t2 or 0), 3),
               status="finished" if (s1 == "finished" and s2 == "finished") else ("timeout" if "timeout" in (s1, s2) else "failed"),
               gen_json=REL(os.path.join(out, base + ".gen.json")), judge_json=REL(os.path.join(out, base + ".judge.json")))
    return rec


def run_tool(tool):
    os.makedirs(os.path.join(HERE, tool), exist_ok=True)
    os.makedirs(os.path.join(RAW, "qtest"), exist_ok=True)
    d = done()
    for c in SMALL_ORDER:
        for v in VARIANTS:
            why = gate(tool, c, v)
            for rep in range(1, REPS + 1):
                key = "%s|%s|%s|%d" % (tool, c, v, rep)
                if key in d:
                    continue
                rec = dict(key=key, tool=tool, circuit=c, variant=v, rep=rep, timeout_s=CAP)
                if why:
                    rec.update(status="NOT RUN", reason=why)
                    append("runs.jsonl", rec)
                    continue
                rec.update(cell_run(tool, c, v, rep))
                append("runs.jsonl", rec)
                if rec["status"] == "timeout":                  # run_tool.py: a timeout ends the repetitions of this cell
                    for r_ in range(rep + 1, REPS + 1):
                        append("runs.jsonl", dict(key="%s|%s|%s|%d" % (tool, c, v, r_), tool=tool, circuit=c, variant=v, rep=r_, status="NOT RUN",
                                                  reason="repetition %d timed out at the %d s cap; not repeated (run_tool.py rule)" % (rep, CAP)))
                    break


if __name__ == "__main__":
    for s in ("raw", "work", "check", "qtest", "muskit", "qmutpy"):
        os.makedirs(os.path.join(HERE, s), exist_ok=True)
    if sys.argv[1] == "prep":
        prep()
    elif sys.argv[1] == "run":
        run_tool(sys.argv[2])
    print("STAGE_DONE", sys.argv[1:])
