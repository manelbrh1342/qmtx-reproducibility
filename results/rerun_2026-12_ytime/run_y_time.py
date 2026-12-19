"""Y.2 / Y.3 timing runs: one session, all three tools, X.3 method (results/rerun_2026-11/x3_time/README.md).
Circuits: the 41 MQT Bench circuits of Y.1 (3-5 qubits, without mqt_grover_5) and mqt_qft_6, _8, _12 (Y.3).
For each rep (1..3), circuit, tool: real run then null run (zero mutants), back to back.
  qtest : pytest tests/benchmarks/test_<tag>.py -q -p no:cacheprovider --qtest-json ... [+ qtest-args]   (as run_B.py / run_B3b.py)
          qtest imported from x3_time/_qtest_bd1b6b8 (clean export of the commit of the Part B runs); null: + -p x3_null_qtest
  Muskit: generation (Muskit env) + judging (qtest env), T = sum of the two processes (as run_B.py);
          null: generation through x3_time/muskit_null_run.py (createMutants made a no-op), then the same judging step on 0 mutants
  QMutPy: Python 3.7 env, mut.py --operator QGD QGI QGR QMD QMI (as run_qmutpy37.py); null: --operator EXS (no try/except in the targets)
The Muskit scripts are copies of partB/scripts and partB3b/scripts with only their output folders changed (kept in scripts/).
Every run is checked: real runs must reproduce the saved Part B counts, null runs must report 0 mutants. The power source is
checked before every circuit; on battery the driver stops (rerun to resume: finished keys are skipped).
Usage: python run_y_time.py"""
import json, os, re, subprocess, sys, time, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
R11 = os.path.join(ROOT, "results", "rerun_2026-11")
XT = os.path.join(R11, "x3_time")
QEXP = os.path.join(XT, "_qtest_bd1b6b8")
Q37 = os.path.join(ROOT, "results", "rerun_2026-12_qmutpy37")
B3B = os.path.join(R11, "partB3b")
PYQ, PYM, PYS = [os.path.join(ROOT, t, ".venv", "Scripts", "python.exe") for t in ("qtest", "muskit", "qmutpy37")]
MUT = os.path.join(ROOT, "qmutpy37", ".venv", "Scripts", "mut.py")
FAMS = "ae bv dj ghz graphstate grover qaoa qft qftentangled qnn qpeexact qpeinexact vqe_real_amp wstate".split()
MQT = ["mqt_%s_%d" % (f, n) for n in (3, 4, 5) for f in FAMS if not (f == "grover" and n == 5)]
QFT = ["mqt_qft_6", "mqt_qft_8", "mqt_qft_12"]
TOOLS = ["qtest", "muskit", "qmutpy37"]
CAP = 1800
SC = os.path.join(HERE, "scripts")
RAW = {"b1": os.path.join(HERE, "work", "raw_b1"), "b3b": os.path.join(HERE, "work", "raw_b3b")}
OUT = os.path.join(HERE, "runs")
LOG = os.path.join(OUT, "runs.jsonl")
fs = lambda p: p.replace("\\", "/")


def make_scripts():
    os.makedirs(SC, exist_ok=True)
    for st, src in (("b1", os.path.join(R11, "partB", "scripts")), ("b3b", os.path.join(B3B, "scripts"))):
        old_raw = fs(os.path.join(R11, "partB", "b1", "muskit_raw")) if st == "b1" else fs(os.path.join(B3B, "muskit_raw"))
        for name in ("muskit_gen.py", "muskit_judge.py"):
            t = open(os.path.join(src, name), encoding="utf-8").read()
            assert t.count(old_raw) >= 1, (st, name, old_raw)
            open(os.path.join(SC, "%s_%s" % (st, name)), "w", encoding="utf-8").write(t.replace(old_raw, fs(RAW[st])))
        os.makedirs(RAW[st], exist_ok=True)


def qtest_args(tf):
    for line in open(os.path.join(ROOT, tf), encoding="utf-8"):
        if line.startswith("# qtest-args:"):
            return line.split(":", 1)[1].split()
    return []


def stage(tag):
    return "b3b" if tag in QFT else "b1"


def expected(tool, tag):
    """Saved Part B counts the real run must reproduce (deterministic fields only)."""
    if tool == "qtest":
        p = os.path.join(B3B, "qtest", tag + ".json") if tag in QFT else os.path.join(R11, "partB", "b1", "qtest", tag + ".rep1.json")
        v = list(json.load(open(p)).values())[0]
        return dict(generated=v["total_generated"], filtered=v["filtered_out"], executed=v["executed"], killed=v["killed"])
    if tool == "muskit":
        p = os.path.join(B3B, "muskit", tag + ".judge.json") if tag in QFT else os.path.join(R11, "partB", "b1", "muskit", tag + ".rep1.judge.json")
        d = json.load(open(p))
        return dict(generated=d["generated"] + d["export_errors"])
    p = os.path.join(Q37, stage(tag), tag + ".rep1.log")
    c = counts("qmutpy37", open(p, encoding="utf-8", errors="replace").read(), None)
    return dict(generated=c["generated"], incompetent=c["incompetent"], killed=c["killed"])


def counts(tool, text, jpath):
    def g(p):
        m = re.search(p, text, re.M)
        return int(m.group(1)) if m else None
    if tool == "qtest":
        if jpath and os.path.exists(jpath):
            v = list(json.load(open(jpath)).values())[0]
            return dict(generated=v["total_generated"], filtered=v["filtered_out"], executed=v["executed"], killed=v["killed"])
        return dict(generated=g(r"Total Generated\s*:\s*(\d+)"))
    if tool == "muskit":
        if jpath and os.path.exists(jpath):
            d = json.load(open(jpath))
            return dict(generated=d["generated"] + d["export_errors"], killed=d["killed"])
        return dict(generated=None)
    inner = re.search(r"Mutation score \[([\d.]+) s\]", text)
    return dict(generated=g(r"^   - all: (\d+)"), incompetent=g(r"^   - incompetent: (\d+)"), killed=g(r"^   - killed: (\d+)"),
                inner_s=float(inner.group(1)) if inner else None)


def run(cmd, log, env):
    t0 = time.perf_counter()
    with open(log, "wb") as f:
        p = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=f, stderr=subprocess.STDOUT)
        try:
            rc = p.wait(timeout=CAP)
        except subprocess.TimeoutExpired:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
            p.wait()
            rc = "timeout"
    return rc, time.perf_counter() - t0


def sh(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=60).stdout.strip()
    except Exception as e:
        return repr(e)


def battery():
    return sh(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Battery).BatteryStatus"])


base = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONWARNINGS="ignore")
ENV = {"qtest": dict(base, PYTHONPATH=os.pathsep.join([QEXP, XT, ROOT])),
       "muskit_gen": dict(base, PYTHONPATH=ROOT, MUSKIT_WORK=os.path.join(HERE, "work", "muskit_work")),
       "q37_b1": dict(base, PYTHONPATH=ROOT), "q37_b3b": dict(base, PYTHONPATH=os.pathsep.join([ROOT, B3B]))}


def one(tool, tag, mode, rep):
    sfx = "%s_%s.rep%d" % (tag, mode, rep)
    d = os.path.join(OUT, tool)
    if tool == "qtest":
        tf = "tests/benchmarks/test_%s.py" % tag
        jp = os.path.join(d, sfx + ".json")
        if os.path.exists(jp):
            os.remove(jp)
        cmd = [PYQ, "-m", "pytest", tf, "-q", "-p", "no:cacheprovider", "--qtest-json", jp] + qtest_args(tf) + (["-p", "x3_null_qtest"] if mode == "null" else [])
        rc, secs = run(cmd, os.path.join(d, sfx + ".log"), ENV["qtest"])
        return dict(rc=rc, seconds=secs, counts=counts("qtest", open(os.path.join(d, sfx + ".log"), encoding="utf-8", errors="replace").read(), jp))
    if tool == "muskit":
        st = stage(tag)
        for fn in (tag + ".gen.json", tag + ".judge.json"):
            if os.path.exists(os.path.join(RAW[st], fn)):
                os.remove(os.path.join(RAW[st], fn))
        gen = os.path.join(SC, st + "_muskit_gen.py")
        cmd = [PYM, gen, tag] if mode == "real" else [PYM, os.path.join(XT, "muskit_null_run.py"), gen, tag]
        r1, s1 = run(cmd, os.path.join(d, sfx + ".gen.log"), ENV["muskit_gen"])
        r2, s2 = run([PYQ, os.path.join(SC, st + "_muskit_judge.py"), tag], os.path.join(d, sfx + ".judge.log"), dict(base, PYTHONPATH=ROOT))
        jp = os.path.join(RAW[st], tag + ".judge.json")
        c = counts("muskit", "", jp)
        if os.path.exists(jp):
            os.replace(jp, os.path.join(d, sfx + ".judge.json"))
        if os.path.exists(os.path.join(RAW[st], tag + ".gen.json")):
            os.remove(os.path.join(RAW[st], tag + ".gen.json"))
        return dict(rc=r1 if r1 != 0 else r2, seconds=s1 + s2, gen_seconds=s1, judge_seconds=s2, counts=c)
    st = stage(tag)
    target, test = (("tool_src.", "qmutpy_tests.test_") if st == "b3b" else ("benchmarks.tool_src.", "tests.qmutpy.test_"))
    ops = ["QGD", "QGI", "QGR", "QMD", "QMI"] if mode == "real" else ["EXS"]
    cmd = [PYS, MUT, "--target", target + tag, "--unit-test", test + tag, "--operator"] + ops + ["--show-mutants"]
    rc, secs = run(cmd, os.path.join(d, sfx + ".log"), ENV["q37_" + st])
    return dict(rc=rc, seconds=secs, counts=counts("qmutpy37", open(os.path.join(d, sfx + ".log"), encoding="utf-8", errors="replace").read(), None))


def main():
    make_scripts()
    for t in TOOLS:
        os.makedirs(os.path.join(OUT, t), exist_ok=True)
    open(os.path.join(OUT, "env.json"), "a").write(json.dumps(dict(
        when=datetime.datetime.now().isoformat(timespec="seconds"), power_plan=sh(["powercfg", "/getactivescheme"]), battery=battery(),
        cpu=sh(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Processor).Name"]),
        qtest_src=QEXP, comparison_head=sh(["git", "-C", ROOT, "rev-parse", "HEAD"]))) + "\n")
    done = {(r["tool"], r["circuit"], r["mode"], r["rep"]) for r in map(json.loads, open(LOG))} if os.path.exists(LOG) else set()
    exp = {(t, c): expected(t, c) for t in TOOLS for c in MQT + QFT}
    bad = 0
    for rep in (1, 2, 3):
        for c in MQT + QFT:
            if all((t, c, m, rep) in done for t in TOOLS for m in ("real", "null")):
                continue
            b = battery()
            if b != "2":
                print("NOT ON AC POWER (BatteryStatus=%s): stopping before %s rep %d" % (b, c, rep), flush=True)
                sys.exit(2)
            for t in TOOLS:
                for mode in ("real", "null"):
                    if (t, c, mode, rep) in done:
                        continue
                    r = one(t, c, mode, rep)
                    want = exp[(t, c)] if mode == "real" else {"generated": 0}
                    ok = r["rc"] == 0 and all(r["counts"].get(f) == v for f, v in want.items())
                    rec = dict(tool=t, circuit=c, mode=mode, rep=rep, battery=b, ok=ok, expected=want,
                               stamp=datetime.datetime.now().isoformat(timespec="seconds"), **r)
                    rec["seconds"] = round(rec["seconds"], 3)
                    open(LOG, "a").write(json.dumps(rec) + "\n")
                    print(json.dumps(rec)[:230], flush=True)
                    bad += not ok
    print("CHECK FAILURES:", bad)
    print("ALLDONE")


main()
