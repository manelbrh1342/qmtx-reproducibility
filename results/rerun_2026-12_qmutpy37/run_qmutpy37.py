"""QMutPy re-run on Python 3.7 (qmutpy37 env, Qiskit 0.24.2) for Part B: the same commands, inputs, caps and repetitions as the
Python 3.8 runs of run_B.py (b1), partB3b/run_B3b.py (QFT 6/8/12) and partB4_other/scripts/run_b4o.py (Bugs4Q).
Only the interpreter changes. Inputs are read from the old folders (not modified); everything is written under this folder.
  python run_qmutpy37.py b3b | b4 | b1 | b1grover     (strictly sequential, 900 s hard cap per process)
b1 = 41 circuits x 3 reps (mqt_grover_5 left out, run last by b1grover; if its rep 1 times out, reps 2 and 3 are not made, as before).
Resumable: finished keys in runs.jsonl are skipped."""
import sys, os, json, time, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OLD = os.path.join(ROOT, "results", "rerun_2026-11")
PY = os.path.join(ROOT, "qmutpy37", ".venv", "Scripts", "python.exe")
MUT = os.path.join(ROOT, "qmutpy37", ".venv", "Scripts", "mut.py")
OPS = ["QGD", "QGI", "QGR", "QMD", "QMI", "--show-mutants"]
REPS, CAP = 3, 900
B3B_P = os.path.join(OLD, "partB3b")
B4_PKG = os.path.join(OLD, "partB4_other", "pkg")
BASE = dict(os.environ, PYTHONWARNINGS="ignore", PYTHONIOENCODING="utf-8", PYTHONUTF8="1")


def run(cmd, log, env):
    t0 = time.perf_counter()
    with open(log, "wb") as f:
        p = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=f, stderr=subprocess.STDOUT)
        try:
            rc = p.wait(timeout=CAP)
            st = "finished" if rc == 0 else "crashed"
        except subprocess.TimeoutExpired:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
            p.wait()
            rc, st = None, "timeout"
    return st, rc, round(time.perf_counter() - t0, 3)


def done(stage):
    p = os.path.join(HERE, stage, "runs.jsonl")
    return {r["key"] for r in map(json.loads, open(p))} if os.path.exists(p) else set()


def append(stage, rec):
    with open(os.path.join(HERE, stage, "runs.jsonl"), "a") as f:
        f.write(json.dumps(rec) + "\n")
    print(json.dumps(rec)[:200], flush=True)


def cells(stage, items, reps):
    """items: (tag, target, unit_test, env)"""
    os.makedirs(os.path.join(HERE, stage), exist_ok=True)
    d = done(stage)
    for tag, target, test, env in items:
        for rep in range(1, reps + 1):
            key = "%s|%d" % (tag, rep)
            if key in d:
                continue
            st, rc, secs = run([PY, MUT, "--target", target, "--unit-test", test, "--operator"] + OPS,
                               os.path.join(HERE, stage, "%s.rep%d.log" % (tag, rep)), env)
            rec = dict(key=key, tag=tag, rep=rep, tool="qmutpy37", status=st, rc=rc, seconds=secs, stamp=time.strftime("%Y-%m-%d %H:%M:%S"))
            append(stage, rec)
            if st != "finished" and rep == 1:
                for r2 in range(2, reps + 1):
                    append(stage, dict(key="%s|%d" % (tag, r2), tag=tag, rep=r2, tool="qmutpy37", status="NOT RUN",
                                       reason="repetition 1 did not finish (%s); not repeated" % st))
                break


def b1_tags():
    seen = []
    for r in map(json.loads, open(os.path.join(OLD, "partB", "b1", "qmutpy", "runs.jsonl"))):
        if r["tag"] not in seen:
            seen.append(r["tag"])
    return seen


if __name__ == "__main__":
    stage = sys.argv[1]
    env1 = dict(BASE, PYTHONPATH=ROOT)
    if stage == "b1":
        cells("b1", [(t, "benchmarks.tool_src." + t, "tests.qmutpy.test_" + t, env1) for t in b1_tags() if t != "mqt_grover_5"], REPS)
    elif stage == "b1grover":
        t = "mqt_grover_5"
        cells("b1", [(t, "benchmarks.tool_src." + t, "tests.qmutpy.test_" + t, env1)], REPS)
    elif stage == "b3b":
        env = dict(BASE, PYTHONPATH=os.pathsep.join([ROOT, B3B_P]))
        cells("b3b", [(t, "tool_src." + t, "qmutpy_tests.test_" + t, env) for t in ("mqt_qft_6", "mqt_qft_8", "mqt_qft_12")], 1)   # one run per cell, as in B3b
    elif stage == "b4":
        env = dict(BASE, PYTHONPATH=ROOT + os.pathsep + B4_PKG)
        cells("b4", [("bugs4q_" + p, "b4o_tool_src.bugs4q_" + p, "b4o_qmutpy_tests.test_bugs4q_" + p, env) for p in ("b08", "b23", "b24", "b25", "b40", "b43")], REPS)
    else:
        sys.exit("stage?")
