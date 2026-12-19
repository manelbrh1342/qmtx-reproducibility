"""Stage 2 (live): run the three tools again, into a fresh folder, and compare the new raw counts with the archived ones.

Nothing is written outside <package>/output/live and <package>/work. The commands are the ones of the original drivers
(bench/run_tool.py, results/rerun_2026-11/run_B.py, results/rerun_2026-12_qmutpy37/run_qmutpy37.py, ...), with one repetition per
cell instead of 3 (or 6), because the chapter's counts do not depend on the repetition (except Muskit and QMutPy kill counts,
which depend on random choices; see the README).

Covered here:   Part A behavioural, operator and structural (qtest, Muskit, QMutPy-3.7),
                Part B Y.1 (qtest, Muskit, QMutPy-3.7 on the 41 MQT Bench circuits), Y.3 and Y.4 (qtest only).
Not re-run here (replay stage only): Y.3/Y.4 Muskit and QMutPy, the side studies of X.2, the sampling check of Y.6, QCRMut.
The timing runs of X.3 and Y.2 are re-run by lib/timing.py (reproduce.bat --timing).
"""
import os, re, sys, csv, json, time, subprocess, shutil, statistics

ORIG_ROOT = "C:/Users/MANEL1/Desktop/comparison (1)"   # absolute path inside the archived Muskit scripts of Part B
FAMS = "ae bv dj ghz graphstate grover qaoa qft qftentangled qnn qpeexact qpeinexact vqe_real_amp wstate".split()
CIRCS = ["bell", "qrng", "ghz", "dj", "grover", "qft", "param", "vqc", "shor"]
PAIRS = ["b08", "b23", "b24", "b25", "b40", "b43"]


def _num(rx, text):
    m = re.search(rx, text, re.M)
    return int(m.group(1)) if m else None


def parse(tool, text):
    """-> dict of counts. tool in qtest | muskit | qmutpy (same definitions as bench/parse_results.py)."""
    if tool == "qtest":
        return dict(generated=_num(r"Total Generated\s*:\s*(\d+)", text), filtered=_num(r"Filtered Out \(Pre-Oracle\)\s*:\s*(\d+)", text),
                    executed=_num(r"Executed Mutants\s*:\s*(\d+)", text), killed=_num(r"Killed Mutants\s*:\s*(\d+)", text))
    if tool == "muskit_op":
        return dict(generated=_num(r"generated=(\d+)", text), killed=_num(r"killed=(\d+)", text), errored=_num(r"errored=(\d+)", text))
    if tool == "muskit":
        g, k, s, e = (_num(r"%s\s*:\s*(\d+)" % w, text) for w in ("Generated", "Killed", "Survived", "Errored"))
        return dict(generated=g, errored=e, executed=None if k is None else k + s, killed=k)
    inner = dict(generated=_num(r"^   - all: (\d+)", text), incompetent=_num(r"^   - incompetent: (\d+)", text),
                 killed_raw=_num(r"^   - killed: (\d+)", text), survived=_num(r"^   - survived: (\d+)", text))
    return inner


def read(p):
    return open(p, encoding="utf-8", errors="replace").read() if os.path.exists(p) else None


class Ctx:
    def __init__(self, root, pkg):
        self.root, self.pkg = root, pkg
        self.R11 = os.path.join(root, "results", "rerun_2026-11")
        self.Q37 = os.path.join(root, "results", "rerun_2026-12_qmutpy37")
        self.PKGS = os.path.join(self.R11, "partA_structural", "pkg")
        py = lambda t: os.path.join(root, "envs", t, "Scripts", "python.exe")
        self.PYQ, self.PYM, self.PY37 = py("qtest"), py("muskit"), py("qmutpy37")
        self.MUT37 = os.path.join(root, "envs", "qmutpy37", "Scripts", "mut.py")
        self.out = os.path.join(pkg, "output", "live")
        self.work = os.path.join(pkg, "work")
        self.base = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1", PYTHONWARNINGS="ignore")

    def env(self, extra_path=None, **kw):
        pp = self.root + ((os.pathsep + extra_path) if extra_path else "")
        return dict(self.base, PYTHONPATH=pp, **kw)


def qtest_args(root, tf):
    for line in open(os.path.join(root, tf), encoding="utf-8"):
        if line.startswith("# qtest-args:"):
            return line.split(":", 1)[1].split()
    return []


def run_proc(cmd, log, env, cwd, cap):
    t0 = time.perf_counter()
    with open(log, "wb") as f:
        p = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=f, stderr=subprocess.STDOUT)
        try:
            rc = p.wait(timeout=cap)
            st = "finished" if rc == 0 else "crashed"
        except subprocess.TimeoutExpired:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
            p.wait()
            rc, st = None, "timeout"
    return st, rc, round(time.perf_counter() - t0, 3)


def make_muskit_b1_scripts(c):
    """Copies of the archived Muskit generate/judge scripts for Part B with only the hard-coded output folder replaced."""
    src = os.path.join(c.root, "results", "rerun_2026-12_ytime", "scripts")
    dst = os.path.join(c.work, "live_scripts")
    os.makedirs(dst, exist_ok=True)
    raw = os.path.join(c.out, "muskit_raw_b1").replace("\\", "/")
    os.makedirs(raw, exist_ok=True)
    old = ORIG_ROOT + "/results/rerun_2026-12_ytime/work/raw_b1"
    for n in ("b1_muskit_gen.py", "b1_muskit_judge.py"):
        t = open(os.path.join(src, n), encoding="utf-8").read()
        assert old in t, (n, "expected archived output path not found")
        t = t.replace(old, raw)
        # the scripts have the repo root hard-coded: point it at this checkout (same value unless the folder was moved)
        t = t.replace(ORIG_ROOT, c.root.replace("\\", "/"))
        open(os.path.join(dst, n), "w", encoding="utf-8").write(t)
    return dst, raw


def make_muskit_struct_scripts(c):
    """Copies of the archived Muskit structural scripts (generate, judge) with the hard-coded folders replaced."""
    src = os.path.join(c.R11, "partA_structural", "scripts")
    dst = os.path.join(c.work, "live_scripts")
    os.makedirs(dst, exist_ok=True)
    raw = os.path.join(c.out, "muskit_raw_struct").replace("\\", "/")
    os.makedirs(raw, exist_ok=True)
    root = c.root.replace("\\", "/")
    old_raw = ORIG_ROOT + "/results/rerun_2026-11/partA_structural/raw/muskit_raw"
    t = open(os.path.join(src, "muskit_gen.py"), encoding="utf-8").read()
    assert old_raw in t, "muskit_gen.py: archived output path not found"
    open(os.path.join(dst, "struct_muskit_gen.py"), "w", encoding="utf-8").write(t.replace(old_raw, raw).replace(ORIG_ROOT, root))
    t = open(os.path.join(src, "muskit_judge_structural.py"), encoding="utf-8").read()
    h = "HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))"
    r = 'R = os.path.join(HERE, "raw", "muskit_raw")'
    assert h in t and r in t, "muskit_judge_structural.py: expected lines not found"
    t = t.replace(h, 'HERE = r"%s/results/rerun_2026-11/partA_structural"' % root).replace(r, 'R = r"%s"' % raw)
    open(os.path.join(dst, "struct_muskit_judge.py"), "w", encoding="utf-8").write(t)
    return dst, raw


def muskit_op_reference(c, ci, k):
    rows = [r for r in csv.DictReader(open(os.path.join(c.R11, "partA_operator", "muskit", "muskit_operator_seed0.csv"))) if r["circuit"] == ci]
    return [dict(generated=len(rows), killed=sum(r[k] == "killed" for r in rows), errored=sum(r[k] not in ("killed", "survived") for r in rows))]


def muskit_struct_reference(c, ci, v):
    out = []
    for l in open(os.path.join(c.R11, "partA_structural", "counts.jsonl")):
        r = json.loads(l)
        if r["key"].startswith("muskit|%s|structural_%s|" % (ci, v)) and r.get("counts"):
            out.append(dict(generated=r["counts"]["generated"], killed=r["counts"]["killed"]))
    return out


def jobs(c, scope):
    """Yield dict(id, group, tool, kind, cmd, env, cap, parse_from, expect_files, deterministic, ...)."""
    J = []
    A = os.path.join(c.R11, "partA")
    O = os.path.join(c.R11, "partA_operator")
    S = os.path.join(c.R11, "partA_structural")
    Q = os.path.join(c.R11, "partA_qmutpy_py37")
    qt = lambda test: [c.PYQ, "-m", "pytest", test, "-p", "no:cacheprovider", "-q"]
    mut = lambda target, unit: [c.PY37, c.MUT37, "--target", target, "--unit-test", unit, "--operator", "QGD", "QGI", "QGR", "QMD", "QMI", "--show-mutants"]
    quick = scope == "quick"
    circs = ["bell"] if quick else CIRCS
    for ci in circs:
        for k in ("strong", "weak"):
            J.append(dict(id="A-beh|qtest|%s|%s" % (ci, k), group="X.1/X.2a behavioural", tool="qtest", cmd=qt("bench/qtest_tests/test_%s_%s.py" % (ci, k)),
                          env=c.env(), exp=os.path.join(A, "qtest", "%s_%s.txt" % (ci, k)), det=["generated", "filtered", "executed", "killed"]))
    for ci in circs:
        for k in ("strong", "weak"):
            if quick and False:
                continue
            J.append(dict(id="A-beh|muskit|%s|%s" % (ci, k), group="X.1/X.2a behavioural", tool="muskit", cmd=[c.PYM, "bench/run_muskit_bench.py", ci, k],
                          env=c.env(), exp=[os.path.join(A, "muskit", n) for n in ("%s_%s.txt" % (ci, k), "%s_%s.rep2.txt" % (ci, k), "%s_%s.rep3.txt" % (ci, k))],
                          det=["generated", "errored"], rnd=["killed"]))
    for ci in circs:
        for k in ("strong", "weak"):
            J.append(dict(id="A-beh|qmutpy37|%s|%s" % (ci, k), group="X.1/X.2a behavioural", tool="qmutpy", cmd=mut("bench.circuits_src." + ci, "bench.qmutpy_tests.test_%s_%s" % (ci, k)),
                          env=c.env(), exp=os.path.join(Q, "%s_%s.txt" % (ci, k)), det=["generated", "incompetent"], rnd=["killed_raw"]))
    for ci in circs:
        for k in ("strong", "weak"):
            J.append(dict(id="A-op|qtest|%s|%s" % (ci, k), group="X.1/X.2b operator", tool="qtest", cmd=qt("bench/qtest_tests/test_%s_operator_%s.py" % (ci, k)),
                          env=c.env(), exp=os.path.join(c.root, "results", "rerun_2026-12_dropequiv", "operator", "%s_%s.txt" % (ci, k)), det=["generated", "filtered", "executed", "killed"]))
    for ci in circs:
        for k in ("strong", "weak"):
            J.append(dict(id="A-op|muskit|%s|%s" % (ci, k), group="X.1/X.2b operator", tool="muskit", parse="muskit_op",
                          cmd=[c.PYM, os.path.join(O, "scripts", "muskit_operator_once.py"), ci, k, os.path.join(c.work, "muskit_op")],
                          env=c.env(), ref=muskit_op_reference(c, ci, k), det=["generated", "errored"], rnd=["killed"]))
    for ci in circs:
        for k in ("strong", "weak"):
            J.append(dict(id="A-op|qmutpy37|%s|%s" % (ci, k), group="X.1/X.2b operator", tool="qmutpy", cmd=mut("bench.circuits_src." + ci, "bench.qmutpy_tests.test_%s_operator_%s" % (ci, k)),
                          env=c.env(), exp=os.path.join(Q, "operator", "%s_operator_%s.txt" % (ci, k)), det=["generated", "incompetent"], rnd=["killed_raw"]))
    for ci in circs:
        for v in ("exact", "loose"):
            J.append(dict(id="A-str|qtest|%s|%s" % (ci, v), group="X.1/X.2c structural", tool="qtest",
                          cmd=qt("results/rerun_2026-11/partA_structural/pkg/as_tests/test_%s_structural_%s.py" % (ci, v)),
                          env=c.env(c.PKGS), exp=os.path.join(S, "qtest", "%s_structural_%s.txt" % (ci, v)), det=["generated", "filtered", "executed", "killed"]))
    for ci in circs:
        for v in ("exact", "loose"):
            J.append(dict(id="A-str|qmutpy37|%s|%s" % (ci, v), group="X.1/X.2c structural", tool="qmutpy",
                          cmd=mut("bench.circuits_src." + ci, "as_qmutpy_tests.test_%s_structural_%s" % (ci, v)), env=c.env(c.PKGS),
                          exp=os.path.join(Q, "structural", "%s_structural_%s.txt" % (ci, v)), det=["generated", "incompetent"], rnd=["killed_raw"]))
    for ci in circs:
        if ci == "shor":
            continue
        for v in ("exact", "loose"):
            J.append(dict(id="A-str|muskit|%s|%s" % (ci, v), group="X.1/X.2c structural", tool="muskit", stage="struct", circ=ci, variant=v,
                          env=c.env(MUSKIT_WORK=os.path.join(c.work, "muskit_struct")), ref=muskit_struct_reference(c, ci, v),
                          det=["generated"], rnd=["killed"], cap=900))
    if quick:
        return J
    tags = ["mqt_%s_%d" % (f, n) for n in (3, 4, 5) for f in FAMS if not (f == "grover" and n == 5)]
    for t in tags:
        tf = "tests/benchmarks/test_%s.py" % t
        J.append(dict(id="B-y1|qtest|%s" % t, group="Y.1/Y.2 MQT Bench", tool="qtest", cmd=qt(tf) + ["--qtest-json", "@JSON@"] + qtest_args(c.root, tf), env=c.env(),
                      exp_json=os.path.join(c.R11, "partB", "b1", "qtest", t + ".rep1.json"), det=["generated", "filtered", "executed", "killed"], cap=1800))
    for t in tags:
        J.append(dict(id="B-y1|qmutpy37|%s" % t, group="Y.1/Y.2 MQT Bench", tool="qmutpy", cmd=mut("benchmarks.tool_src." + t, "tests.qmutpy.test_" + t), env=c.env(),
                      exp=os.path.join(c.Q37, "b1", t + ".rep1.log"), det=["generated", "incompetent"], rnd=["killed_raw"], cap=900))
    for t in tags:
        J.append(dict(id="B-y1|muskit|%s" % t, group="Y.1/Y.2 MQT Bench", tool="muskit_b", tag=t, env=c.env(MUSKIT_WORK=os.path.join(c.work, "muskit_work")),
                      exp_json=os.path.join(c.R11, "partB", "b1", "muskit", t + ".rep1.judge.json"), det=["generated"], rnd=["killed"], cap=900))
    for t in ("mqt_qft_6", "mqt_qft_8", "mqt_qft_12"):
        tf = "tests/benchmarks/test_%s.py" % t
        J.append(dict(id="B-y3|qtest|%s" % t, group="Y.3 QFT growth", tool="qtest", cmd=qt(tf) + ["--qtest-json", "@JSON@"], env=c.env(),
                      exp_json=os.path.join(c.R11, "partB3b", "qtest", t + ".json"), det=["generated", "filtered", "executed", "killed"], cap=900))
    for p in PAIRS:
        tf = "tests/benchmarks/test_bugs4q_%s.py" % p
        J.append(dict(id="B-y4|qtest|%s" % p, group="Y.4 Bugs4Q", tool="qtest", cmd=qt(tf) + ["--qtest-json", "@JSON@"] + qtest_args(c.root, tf), env=c.env(),
                      exp_json=os.path.join(c.R11, "partB", "b4", p + ".json"), det=["generated", "filtered", "executed", "killed"], cap=1800))
    return J


def qjson(path):
    v = list(json.load(open(path)).values())[0]
    return dict(generated=v["total_generated"], filtered=v["filtered_out"], executed=v["executed"], killed=v["killed"])


def execute(c, job, mk_scripts, mk_struct=None):
    """Run one job; return dict(fresh=..., status, seconds, log)."""
    lid = re.sub(r"[^\w.-]+", "_", job["id"])
    logdir = os.path.join(c.out, "logs")
    os.makedirs(logdir, exist_ok=True)
    log = os.path.join(logdir, lid + ".txt")
    cap = job.get("cap", 1800)
    if job["tool"] == "muskit_b":
        gdir, raw = mk_scripts
        t = job["tag"]
        for f in (os.path.join(raw, t + ".gen.json"), os.path.join(raw, t + ".judge.json")):
            if os.path.exists(f):
                os.remove(f)
        s1, r1, t1 = run_proc([c.PYM, os.path.join(gdir, "b1_muskit_gen.py"), t], log + ".gen", job["env"], c.root, 900)
        s2, t2 = None, 0
        if os.path.exists(os.path.join(raw, t + ".gen.json")):
            s2, r2, t2 = run_proc([c.PYQ, os.path.join(gdir, "b1_muskit_judge.py"), t], log + ".judge", job["env"], c.root, 900)
        jp = os.path.join(raw, t + ".judge.json")
        fresh = {}
        if os.path.exists(jp):
            shutil.copy(jp, log + ".judge.json")
            d = json.load(open(jp))
            fresh = dict(generated=d["generated"] + d["export_errors"], killed=d["killed"])
        return dict(status="finished" if (s1 == "finished" and s2 == "finished") else "failed", seconds=round(t1 + t2, 3), fresh=fresh)
    if job.get("stage") == "struct":
        gdir, raw = mk_struct
        ci, v = job["circ"], "structural_" + job["variant"]
        jp = os.path.join(raw, "%s_%s.judge.json" % (ci, v))
        for f in (os.path.join(raw, ci + ".gen.json"), jp):
            if os.path.exists(f):
                os.remove(f)
        s1, r1, t1 = run_proc([c.PYM, os.path.join(gdir, "struct_muskit_gen.py"), ci], log + ".gen", job["env"], c.root, cap)
        s2, t2 = None, 0
        if os.path.exists(os.path.join(raw, ci + ".gen.json")):
            s2, r2, t2 = run_proc([c.PYQ, os.path.join(gdir, "struct_muskit_judge.py"), ci, v], log + ".judge", c.env(), c.root, cap)
        fresh = {}
        if os.path.exists(jp):
            shutil.copy(jp, log + ".judge.json")
            d = json.load(open(jp))
            fresh = dict(generated=d["mutants_exported"] + d["export_errors"], killed=d["killed"])
        return dict(status="finished" if (s1 == "finished" and s2 == "finished") else "failed", seconds=round(t1 + t2, 3), fresh=fresh)
    cmd = list(job["cmd"])
    jpath = None
    if "@JSON@" in cmd:
        jpath = os.path.join(logdir, lid + ".json")
        cmd[cmd.index("@JSON@")] = jpath
    st, rc, secs = run_proc(cmd, log, job["env"], c.root, cap)
    if jpath and os.path.exists(jpath):
        fresh = qjson(jpath)
    else:
        fresh = parse(job.get("parse", job["tool"]), read(log) or "")
    return dict(status=st, seconds=secs, fresh=fresh)


def expected(job):
    if "ref" in job:
        return job["ref"] or None
    if "exp_json" in job:
        p = job["exp_json"]
        if not os.path.exists(p):
            return None
        if job["tool"] == "muskit_b":
            d = json.load(open(p))
            return [dict(generated=d["generated"] + d["export_errors"], killed=d["killed"])]
        return [qjson(p)]
    paths = job["exp"] if isinstance(job["exp"], list) else [job["exp"]]
    out = [parse(job["tool"], read(p)) for p in paths if read(p) is not None]
    return out or None


def compare(job, res):
    exp = expected(job)
    row = dict(id=job["id"], group=job["group"], tool=job["tool"], status=res["status"], seconds=res["seconds"])
    if exp is None:
        row.update(verdict="NO ARCHIVED REFERENCE", detail="")
        return row
    fresh = res["fresh"]
    bad, det = [], []
    for k in job.get("det", []):
        e = exp[0].get(k)
        f = fresh.get(k)
        det.append("%s %s/%s" % (k, f, e))
        if f != e:
            bad.append(k)
    rnd = []
    for k in job.get("rnd", []):
        vals = [x.get(k) for x in exp if x.get(k) is not None]
        f = fresh.get(k)
        rnd.append("%s fresh %s, archived %s" % (k, f, "/".join(map(str, vals))))
    if res["status"] != "finished" and not fresh:
        row.update(verdict="RUN FAILED (%s)" % res["status"], detail="; ".join(det))
    elif bad:
        row.update(verdict="DIFFERS", detail="; ".join(det + rnd))
    else:
        row.update(verdict="MATCH", detail="; ".join(det + rnd))
    return row


def run(root, pkg, scope="full", log=print, resume=True):
    c = Ctx(root, pkg)
    os.makedirs(c.out, exist_ok=True)
    os.makedirs(c.work, exist_ok=True)
    for p in (c.PYQ, c.PYM, c.PY37):
        if not os.path.exists(p):
            raise SystemExit("missing interpreter: %s (see README, section Environments)" % p)
    J = jobs(c, scope)
    mk = make_muskit_b1_scripts(c) if any(j["tool"] == "muskit_b" for j in J) else None
    mks = make_muskit_struct_scripts(c) if any(j.get("stage") == "struct" for j in J) else None
    rpath = os.path.join(c.out, "live_results.jsonl")
    done = {}
    if resume and os.path.exists(rpath):
        for l in open(rpath):
            r = json.loads(l)
            done[r["id"]] = r
    elif os.path.exists(rpath):
        os.remove(rpath)
    t_all = time.time()
    for i, j in enumerate(J, 1):
        if j["id"] in done:
            continue
        res = execute(c, j, mk, mks)
        row = compare(j, res)
        row["fresh"] = res["fresh"]
        with open(rpath, "a") as f:
            f.write(json.dumps(row) + "\n")
        done[j["id"]] = row
        log("  [%3d/%d] %-34s %-9s %7.1fs  %s" % (i, len(J), j["id"], row["verdict"], row["seconds"], row["detail"][:70]))
    return [done[j["id"]] for j in J if j["id"] in done], time.time() - t_all
