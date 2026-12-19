"""Part B driver (new file; no existing file is edited). Stages: b1 (qtest, muskit, qmutpy), b2 (qcrmut), b3 (qtest scale), b4 (bugs4q).
python results/rerun_2026-11/run_B.py <stage> [tool]
Existing benchmark scripts hardcode Linux paths and write into results/raw (which holds old results), so this driver reproduces their
commands with Windows interpreters and writes only under results/rerun_2026-11/partB. The Muskit generation/judging scripts and the Bugs4Q
buggy check are copied byte for byte, with only the root path and the output folder replaced (copies are kept in partB/scripts)."""
import sys, os, re, json, time, subprocess, statistics, shutil

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
B = os.path.join(ROOT, "results", "rerun_2026-11", "partB")
SC = os.path.join(B, "scripts")
PYQ, PYM, PYS, PYC = [os.path.join(ROOT, t, ".venv", "Scripts", "python.exe") for t in ("qtest", "muskit", "qmutpy", "qcrmut")]
FAMS = "ae bv dj ghz graphstate grover qaoa qft qftentangled qnn qpeexact qpeinexact vqe_real_amp wstate".split()
REPS = 3
ENV = dict(os.environ, PYTHONWARNINGS="ignore", PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONPATH=ROOT,
           MUSKIT_WORK=os.path.join(B, "work", "muskit_work"))


def run(cmd, log, timeout):
    t0 = time.perf_counter()
    with open(log, "wb") as f:
        p = subprocess.Popen(cmd, cwd=ROOT, env=ENV, stdout=f, stderr=subprocess.STDOUT)
        try:
            rc = p.wait(timeout=timeout)
            st = "finished" if rc == 0 else "crashed"
        except subprocess.TimeoutExpired:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
            p.wait()
            rc, st = None, "timeout"
    return st, rc, round(time.perf_counter() - t0, 3)


def append(stage, rec):
    with open(os.path.join(B, stage, "runs.jsonl"), "a") as f:
        f.write(json.dumps(rec) + "\n")
    print(json.dumps(rec)[:200], flush=True)


def done(stage):
    p = os.path.join(B, stage, "runs.jsonl")
    return {(r["key"]) for r in map(json.loads, open(p))} if os.path.exists(p) else set()


def qtest_args(tf):
    for line in open(os.path.join(ROOT, tf), encoding="utf-8"):
        if line.startswith("# qtest-args:"):
            return line.split(":", 1)[1].split()
    return []


def make_scripts():
    os.makedirs(SC, exist_ok=True)
    rawm = (B + "/b1/muskit_raw").replace("\\", "/")
    root = ROOT.replace("\\", "/")
    spec = [
        ("run_muskit_gen.py", "muskit_gen.py", [('ROOT = Path(__file__).resolve().parent.parent', 'ROOT = Path(r"%s")' % root),
                                                ('os.makedirs(ROOT / "results/raw/muskit", exist_ok=True)', 'os.makedirs(r"%s", exist_ok=True)' % rawm),
                                                ('open(ROOT / "results/raw/muskit" / (tag + ".gen.json"), "w")', 'open(r"%s/" % "' + rawm + '" + tag + ".gen.json", "w")')]),
        ("run_muskit_judge.py", "muskit_judge.py", [('sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))', 'sys.path.insert(0, r"%s")' % root),
                                                    ('R = "results/raw/muskit"', 'R = r"%s"' % rawm)]),
        ("run_bugs4q_buggy.py", "bugs4q_buggy.py", [('sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))', 'sys.path.insert(0, r"%s")' % root),
                                                    ('os.makedirs("results/raw/bugs4q", exist_ok=True); json.dump(out, open("results/raw/bugs4q/buggy_check.json", "w"), indent=1)',
                                                     'os.makedirs(r"%s/b4", exist_ok=True); json.dump(out, open(r"%s/b4/buggy_check.json", "w"), indent=1)' % (B.replace("\\", "/"), B.replace("\\", "/")))]),
    ]
    for src, dst, subs in spec:
        t = open(os.path.join(ROOT, "benchmarks", src), encoding="utf-8").read()
        for a, b in subs:
            assert a in t, (src, a)
            t = t.replace(a, b)
        open(os.path.join(SC, dst), "w", encoding="utf-8").write(t)
    open(os.path.join(SC, "qcrmut_mqt.py"), "w", encoding="utf-8").write('''import sys, os, importlib
ROOT = r"%s"
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "qcrmut_src", "QCRMutPaper-main", "QCRMut"))
sys.path.insert(0, os.path.join(ROOT, "bench", "qcrmut_patched"))
sys.stdout.reconfigure(encoding="utf-8")
print("[PATCHED RUN] using bench/qcrmut_patched (validAttrChange call site fixed)")
from QCRMut import QMutation_AlgorithmTestingStructure, Q_Test
import QCRMut
print("[QCRMut loaded from]", os.path.dirname(QCRMut.__file__))
tag = sys.argv[1]
mod = importlib.import_module("benchmarks.tool_src." + tag)
n = mod.build().num_qubits
def _inputs(): return ["0"]
def _setup(mutant, inp): pass
if __name__ == "__main__":
    struct = QMutation_AlgorithmTestingStructure(tag, mod.build, inputGen=_inputs, inputSetUp=_setup, measurementSetUp=list(range(n)))
    runner = Q_Test(test_struct=struct, QCRMut_kwarg={"seed": 42, "exhaustive": False}, execution_arguments={"num_proc": 1, "save_results": False})
    score, res = runner.run()
    print()
    print("Mutation score: %%.2f%%%%" %% score)
    print("Total mutants:  %%s" %% res["num_mutants"])
    print("Kills by input: %%s" %% res["kills"])
''' % ROOT)


def tags(sizes):
    return ["mqt_%s_%d" % (f, n) for n in sizes for f in FAMS]


def b1(tool):
    out = os.path.join(B, "b1", tool)
    os.makedirs(out, exist_ok=True)
    d = done("b1/" + tool)
    for tag in tags((3, 4, 5)):
        for rep in range(1, REPS + 1):
            key = "%s|%d" % (tag, rep)
            if key in d:
                continue
            rec = dict(key=key, tag=tag, rep=rep, tool=tool)
            if tool == "qtest":
                tf = "tests/benchmarks/test_%s.py" % tag
                st, rc, secs = run([PYQ, "-m", "pytest", tf, "-q", "-p", "no:cacheprovider", "--qtest-json", os.path.join(out, "%s.rep%d.json" % (tag, rep))] + qtest_args(tf),
                                   os.path.join(out, "%s.rep%d.log" % (tag, rep)), 1800)
                rec.update(status=st, rc=rc, seconds=secs)
            elif tool == "muskit":
                raw = os.path.join(B, "b1", "muskit_raw")
                os.makedirs(raw, exist_ok=True)
                s1, r1, t1 = run([PYM, os.path.join(SC, "muskit_gen.py"), tag], os.path.join(out, "%s.rep%d.gen.log" % (tag, rep)), 900)
                rec.update(gen_status=s1, gen_rc=r1, gen_seconds=t1)
                s2 = r2 = t2 = None
                if os.path.exists(os.path.join(raw, tag + ".gen.json")):
                    shutil.copy(os.path.join(raw, tag + ".gen.json"), os.path.join(out, "%s.rep%d.gen.json" % (tag, rep)))
                    jp = os.path.join(raw, tag + ".judge.json")
                    if os.path.exists(jp):
                        os.remove(jp)
                    s2, r2, t2 = run([PYQ, os.path.join(SC, "muskit_judge.py"), tag], os.path.join(out, "%s.rep%d.judge.log" % (tag, rep)), 900)
                    if os.path.exists(jp):
                        shutil.copy(jp, os.path.join(out, "%s.rep%d.judge.json" % (tag, rep)))
                    os.remove(os.path.join(raw, tag + ".gen.json"))
                rec.update(judge_status=s2, judge_rc=r2, judge_seconds=t2, seconds=round(t1 + (t2 or 0), 3),
                           status="finished" if (s1 == "finished" and s2 == "finished") else "failed")
            else:
                st, rc, secs = run([PYS, os.path.join(ROOT, "qmutpy", ".venv", "Scripts", "mut.py"), "--target", "benchmarks.tool_src." + tag, "--unit-test", "tests.qmutpy.test_" + tag,
                                    "--operator", "QGD", "QGI", "QGR", "QMD", "QMI", "--show-mutants"], os.path.join(out, "%s.rep%d.log" % (tag, rep)), 900)
                rec.update(status=st, rc=rc, seconds=secs)
            append("b1/" + tool, rec)
            if rec["status"] != "finished" and rep == 1:
                for r2_ in range(2, REPS + 1):
                    append("b1/" + tool, dict(key="%s|%d" % (tag, r2_), tag=tag, rep=r2_, tool=tool, status="NOT RUN", reason="repetition 1 did not finish (%s); not repeated" % rec["status"]))
                break


def b2():
    out = os.path.join(B, "b2")
    d = done("b2")
    for tag in tags((3, 4, 5)):
        if tag in d:
            continue
        st, rc, secs = run([PYC, os.path.join(SC, "qcrmut_mqt.py"), tag], os.path.join(out, tag + ".txt"), 1800)
        append("b2", dict(key=tag, tag=tag, status=st, rc=rc, seconds=secs, file="results/rerun_2026-11/partB/b2/%s.txt" % tag))


def est_seconds(t):
    m = re.search(r"Estimated Full Run\s*:\s*about ([\d.]+) (s|min|h)", t)
    return float(m.group(1)) * {"s": 1, "min": 60, "h": 3600}[m.group(2)] if m else None


def b3():
    out = os.path.join(B, "b3")
    d = done("b3")
    for n in (6, 7, 8, 10, 12):
        for f in FAMS:
            tag = "mqt_%s_%d" % (f, n)
            if tag in d:
                continue
            tf = "tests/benchmarks/test_%s.py" % tag
            rec = dict(key=tag, tag=tag, family=f, qubits=n)
            st, rc, t_est = run([PYQ, "-m", "pytest", tf, "-q", "-p", "no:cacheprovider", "--estimate"] + qtest_args(tf), os.path.join(out, tag + ".estimate.log"), 1800)
            txt = open(os.path.join(out, tag + ".estimate.log"), encoding="utf-8", errors="replace").read()
            est = est_seconds(txt)
            rec.update(estimate_status=st, estimate_rc=rc, estimate_wall_s=t_est, estimate_full_run_s=est)
            if st == "timeout":
                rec.update(status="SKIPPED", reason="estimate phase alone exceeded 30 min")
            elif est is None:
                rec.update(status="FAILED", reason="no estimate printed (rc=%s)" % rc, tail=txt[-500:])
            elif est > 1800:
                rec.update(status="SKIPPED", reason="estimated full run %.0f s above 30 min" % est)
            else:
                budget = max(60, int(1800 - t_est))
                st, rc, secs = run([PYQ, "-m", "pytest", tf, "-q", "-p", "no:cacheprovider", "--qtest-json", os.path.join(out, tag + ".json")] + qtest_args(tf),
                                   os.path.join(out, tag + ".run.log"), budget)
                rec.update(run_status=st, run_rc=rc, run_wall_s=secs, budget_s=budget, status="ok" if st == "finished" else "FAILED")
                if st != "finished":
                    tl = open(os.path.join(out, tag + ".run.log"), encoding="utf-8", errors="replace").read()[-500:]
                    rec.update(reason="timeout within the 30 min cap" if st == "timeout" else "process error rc=%s" % rc, tail=tl)
            append("b3", rec)


def b4():
    out = os.path.join(B, "b4")
    d = done("b4")
    for p in ("b08", "b23", "b24", "b25", "b40", "b43"):
        if p in d:
            continue
        tf = "tests/benchmarks/test_bugs4q_%s.py" % p
        st, rc, secs = run([PYQ, "-m", "pytest", tf, "-q", "-p", "no:cacheprovider", "--qtest-json", os.path.join(out, p + ".json")] + qtest_args(tf), os.path.join(out, p + ".log"), 1800)
        append("b4", dict(key=p, pair=p, status=st, rc=rc, seconds=secs, args=qtest_args(tf)))
    if "buggy_check" not in d:
        st, rc, secs = run([PYQ, os.path.join(SC, "bugs4q_buggy.py")], os.path.join(out, "buggy_check.log"), 1800)
        append("b4", dict(key="buggy_check", status=st, rc=rc, seconds=secs))


if __name__ == "__main__":
    stage = sys.argv[1]
    make_scripts()
    for s in ("b1/qtest", "b1/muskit", "b1/qmutpy", "b2", "b3", "b4", "work"):
        os.makedirs(os.path.join(B, s), exist_ok=True)
    if stage == "b1":
        b1(sys.argv[2])
    elif stage == "b2":
        b2()
    elif stage == "b3":
        b3()
    elif stage == "b4":
        b4()
    elif stage == "scripts":
        pass
    print("STAGE_DONE", stage, sys.argv[2:])
