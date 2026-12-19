"""Timing re-run of X.3 (Part A) and Y.2/Y.3 (Part B): reproduce.bat --timing

For every cell (circuit, tool, oracle) it times two whole processes back to back, as the archived timing runs did:
  real  the tool's normal command,
  null  the same command with zero mutants (the fixed cost F):
          qtest   + -p x3_null_qtest (generate_all_mutants returns [])
          Muskit  muskit_null_run.py <the same script> (createMutants made a no-op)
          QMutPy  mut.py with operator EXS only (no mutants in these circuits; the original is still imported and tested)
T - F is all the mutant work. Each cell is run in `reps` repetitions (3 by default, 1 with --quick); the median is used.

What is judged: every real run must reproduce the deterministic mutant counts of the archived runs, every null run must
report 0 mutants, and in Part B qtest must be faster than Muskit and than QMutPy on each circuit (total time and per
generated mutant). Times are not compared for equality: they depend on the machine, and the compiled qtest of this package
is faster than the build that made the archived qtest times. Archived times are printed next to the fresh ones.
"""
import os, re, sys, json, time, shutil, statistics, subprocess, datetime, collections
import live

TESTS = [("behavioural", "A-beh", ("strong", "weak")), ("operator", "A-op", ("strong", "weak")), ("structural", "A-str", ("exact", "loose"))]
TOOLS = ("qtest", "muskit", "qmutpy37")
FAMS = live.FAMS
MQT = ["mqt_%s_%d" % (f, n) for n in (3, 4, 5) for f in FAMS if not (f == "grover" and n == 5)]
QFT = ["mqt_qft_6", "mqt_qft_8", "mqt_qft_12"]
QUICK_B = ["mqt_ghz_3", "mqt_dj_3", "mqt_qft_3"]
CAP = 1800


class T:
    def __init__(self, root, pkg, quick, reps):
        self.c = live.Ctx(root, pkg)
        self.quick, self.reps = quick, reps
        self.out = os.path.join(pkg, "output", "timing")
        self.c.out = self.out
        self.logs = os.path.join(self.out, "logs")
        self.work = os.path.join(pkg, "work", "timing")
        self.x3 = os.path.join(self.c.R11, "x3_time")
        self.B3B = os.path.join(self.c.R11, "partB3b")
        self.null_run = os.path.join(self.x3, "muskit_null_run.py")
        self.op_script = os.path.join(self.c.R11, "partA_operator", "scripts", "muskit_operator_once.py")
        for d in (self.logs, self.work):
            os.makedirs(d, exist_ok=True)

    def env(self, qtest=False, extra=None, **kw):
        paths = [self.c.root] + ([extra] if extra else []) + ([self.x3] if qtest else [])
        return dict(self.c.base, PYTHONPATH=os.pathsep.join(paths), **kw)


def y_scripts(t):
    """Copies of the archived Muskit generate/judge scripts of Part B with the hard-coded folders replaced."""
    c = t.c
    src = os.path.join(c.root, "results", "rerun_2026-12_ytime", "scripts")
    dst = os.path.join(t.work, "scripts")
    os.makedirs(dst, exist_ok=True)
    root = c.root.replace("\\", "/")
    raw = {}
    for st in ("b1", "b3b"):
        raw[st] = os.path.join(t.work, "raw_" + st).replace("\\", "/")
        os.makedirs(raw[st], exist_ok=True)
        old = live.ORIG_ROOT + "/results/rerun_2026-12_ytime/work/raw_" + st
        for n in ("muskit_gen.py", "muskit_judge.py"):
            s = open(os.path.join(src, "%s_%s" % (st, n)), encoding="utf-8").read()
            assert old in s, (st, n)
            open(os.path.join(dst, "%s_%s" % (st, n)), "w", encoding="utf-8").write(s.replace(old, raw[st]).replace(live.ORIG_ROOT, root))
    return dst, raw


def stage_of(tag):
    return "b3b" if tag in QFT else "b1"


def cells(t):
    c = t.c
    circs = ["bell"] if t.quick else live.CIRCS
    idx = {j["id"]: j for j in live.jobs(c, "full")}
    out = []
    for test, pre, oracles in TESTS:
        for ci in circs:
            for tool in TOOLS:
                if tool == "muskit" and test == "structural" and ci == "shor":
                    continue
                for o in oracles:
                    out.append(dict(part="A", test=test, tool=tool, circuit=ci, oracle=o, job=idx["%s|%s|%s|%s" % (pre, tool, ci, o)]))
    tags = QUICK_B if t.quick else MQT + QFT
    for tag in tags:
        for tool in TOOLS:
            out.append(dict(part="B", test="mqt", tool=tool, circuit=tag, oracle="", job=None))
    return out


def key(cell):
    return "|".join((cell["part"], cell["test"], cell["tool"], cell["circuit"], cell["oracle"]))


def null_ops(cmd):
    i = cmd.index("--operator")
    j = cmd.index("--show-mutants")
    return cmd[:i + 1] + ["EXS"] + cmd[j:]


def stages(t, cell, mode, ys, jpath):
    """List of (cmd, env, role); the time of a run is the sum over its stages."""
    c, null = t.c, mode == "null"
    tool, ci, o = cell["tool"], cell["circuit"], cell["oracle"]
    if cell["part"] == "A":
        job = cell["job"]
        if tool == "qtest":
            return [(job["cmd"] + (["-p", "x3_null_qtest"] if null else []), dict(job["env"], PYTHONPATH=job["env"]["PYTHONPATH"] + os.pathsep + t.x3), "run")]
        if tool == "qmutpy37":
            return [(null_ops(job["cmd"]) if null else job["cmd"], job["env"], "run")]
        if job.get("stage") == "struct":
            gdir, raw = ys["struct"]
            for f in (os.path.join(raw, ci + ".gen.json"), os.path.join(raw, "%s_structural_%s.judge.json" % (ci, o))):
                if os.path.exists(f):
                    os.remove(f)
            gen = [c.PYM, os.path.join(gdir, "struct_muskit_gen.py"), ci]
            if null:
                gen = [c.PYM, t.null_run, os.path.join(gdir, "struct_muskit_gen.py"), ci]
            return [(gen, job["env"], "gen"), ([c.PYQ, os.path.join(gdir, "struct_muskit_judge.py"), ci, "structural_" + o], c.env(), "judge")]
        cmd = job["cmd"]
        return [(([cmd[0], t.null_run] + cmd[1:]) if null else cmd, job["env"], "run")]
    qt = [c.PYQ, "-m", "pytest", "tests/benchmarks/test_%s.py" % ci, "-q", "-p", "no:cacheprovider", "--qtest-json", jpath]
    if tool == "qtest":
        tf = "tests/benchmarks/test_%s.py" % ci
        return [(qt + live.qtest_args(c.root, tf) + (["-p", "x3_null_qtest"] if null else []), t.env(qtest=True), "run")]
    st = stage_of(ci)
    if tool == "muskit":
        gdir, raw = ys["y"]
        for fn in (ci + ".gen.json", ci + ".judge.json"):
            if os.path.exists(os.path.join(raw[st], fn)):
                os.remove(os.path.join(raw[st], fn))
        gen = os.path.join(gdir, st + "_muskit_gen.py")
        return [(([c.PYM, t.null_run, gen, ci]) if null else [c.PYM, gen, ci], t.env(MUSKIT_WORK=os.path.join(t.work, "muskit_work")), "gen"),
                ([c.PYQ, os.path.join(gdir, st + "_muskit_judge.py"), ci], t.env(), "judge")]
    if st == "b3b":
        target, test, extra = "tool_src." + ci, "qmutpy_tests.test_" + ci, t.B3B
    else:
        target, test, extra = "benchmarks.tool_src." + ci, "tests.qmutpy.test_" + ci, None
    ops = ["EXS"] if null else ["QGD", "QGI", "QGR", "QMD", "QMI"]
    return [([c.PY37, c.MUT37, "--target", target, "--unit-test", test, "--operator"] + ops + ["--show-mutants"], t.env(extra=extra), "run")]


def fresh_counts(t, cell, ys, jpath, logs):
    c = t.c
    tool = cell["tool"]
    text = "".join(live.read(p) or "" for p in logs)
    if cell["part"] == "A":
        if tool == "qtest":
            return live.parse("qtest", text)
        if tool == "qmutpy37":
            return live.parse("qmutpy", text)
        if cell["job"].get("stage") == "struct":
            raw = ys["struct"][1]
            jp = os.path.join(raw, "%s_structural_%s.judge.json" % (cell["circuit"], cell["oracle"]))
            if not os.path.exists(jp):
                return {}
            d = json.load(open(jp))
            return dict(generated=d["mutants_exported"] + d["export_errors"], killed=d["killed"])
        return live.parse(cell["job"].get("parse", "muskit"), text)
    if tool == "qtest":
        if os.path.exists(jpath):
            return live.qjson(jpath)
        return dict(generated=live.parse("qtest", text).get("generated"))
    if tool == "muskit":
        jp = os.path.join(ys["y"][1][stage_of(cell["circuit"])], cell["circuit"] + ".judge.json")
        if not os.path.exists(jp):
            return {}
        d = json.load(open(jp))
        return dict(generated=d["generated"] + d["export_errors"], killed=d["killed"])
    return live.parse("qmutpy", text)


def expected(t, cell):
    """Deterministic counts of the archived runs that a real run must reproduce."""
    c = t.c
    if cell["part"] == "A":
        e = live.expected(cell["job"])
        return {k: e[0].get(k) for k in cell["job"]["det"]} if e else None
    tool, tag = cell["tool"], cell["circuit"]
    q = tag in QFT
    if tool == "qtest":
        p = os.path.join(t.B3B, "qtest", tag + ".json") if q else os.path.join(c.R11, "partB", "b1", "qtest", tag + ".rep1.json")
        return live.qjson(p)
    if tool == "muskit":
        p = os.path.join(t.B3B, "muskit", tag + ".judge.json") if q else os.path.join(c.R11, "partB", "b1", "muskit", tag + ".rep1.judge.json")
        d = json.load(open(p))
        return dict(generated=d["generated"] + d["export_errors"])
    p = os.path.join(c.Q37, "b3b" if q else "b1", tag + ".rep1.log")
    e = live.parse("qmutpy", live.read(p) or "")
    return dict(generated=e["generated"], incompetent=e["incompetent"])


def run_once(t, cell, mode, rep, ys):
    k = key(cell)
    stem = re.sub(r"[^\w.-]+", "_", "%s_%s_rep%d" % (k, mode, rep))
    jpath = os.path.join(t.logs, stem + ".json")
    if os.path.exists(jpath):
        os.remove(jpath)
    secs, rcs, logs = 0.0, [], []
    for n, (cmd, env, role) in enumerate(stages(t, cell, mode, ys, jpath)):
        log = os.path.join(t.logs, "%s.%d%s.txt" % (stem, n, role))
        st, rc, s = live.run_proc(cmd, log, env, t.c.root, CAP)
        secs += s
        rcs.append(rc)
        logs.append(log)
    got = fresh_counts(t, cell, ys, jpath, logs)
    if mode == "real":
        want = expected(t, cell) or {}
    else:
        want = {"generated": 0}
    ok = all(r == 0 for r in rcs) and bool(got) and all(got.get(f) == v for f, v in want.items())
    return dict(key=k, part=cell["part"], test=cell["test"], tool=cell["tool"], circuit=cell["circuit"], oracle=cell["oracle"], mode=mode, rep=rep,
                seconds=round(secs, 3), rc=rcs, counts=got, expected=want, ok=ok)


def power_state():
    def sh(cmd):
        try:
            return subprocess.run(cmd, capture_output=True, text=True, timeout=60).stdout.strip()
        except Exception as e:
            return repr(e)
    return dict(when=datetime.datetime.now().isoformat(timespec="seconds"),
                power_plan=sh(["powercfg", "/getactivescheme"]),
                battery_status=sh(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Battery).BatteryStatus"]),
                cpu=sh(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Processor).Name"]))


def load_archive(root):
    """Archived timing records by cell key: {key: {"real": [s...], "null": [s...], "G": generated}}."""
    R = os.path.join(root, "results")
    x3 = os.path.join(R, "rerun_2026-11", "x3_time")
    de = os.path.join(R, "rerun_2026-12_dropequiv", "timing")
    files = [(x3, "runs", None), (x3, "runs_s2", None), (x3, "runs_ops", "skip_qtest_operator"), (x3, "runs_ops_s2", "skip_qtest_operator"),
             (de, "runs_ops_de", None), (de, "runs_ops_de_s2", None),
             (os.path.join(R, "rerun_2026-12_ytime"), "runs", None)]
    arch = collections.defaultdict(lambda: dict(real=[], null=[], G=None))
    for base, d, flag in files:
        p = os.path.join(base, d, "runs.jsonl")
        if not os.path.exists(p):
            continue
        for l in open(p):
            r = json.loads(l)
            if not r.get("ok", True):
                continue
            tool = r["tool"]
            if flag and tool == "qtest" and r.get("test") == "operator":
                continue
            part = "B" if "oracle" not in r else "A"
            test = r.get("test", "behavioural") if part == "A" else "mqt"
            k = "|".join((part, test, tool, r["circuit"], r.get("oracle", "")))
            arch[k][r["mode"]].append(r["seconds"])
            if r["mode"] == "real":
                arch[k]["G"] = r["counts"].get("generated")
    return arch


def med(v):
    return statistics.median(v) if v else None


def summarize(t, recs, cl):
    arch = load_archive(t.c.root)
    by = collections.defaultdict(lambda: dict(real=[], null=[], G=None))
    for r in recs:
        by[r["key"]][r["mode"]].append(r["seconds"])
        if r["mode"] == "real":
            by[r["key"]]["G"] = r["counts"].get("generated")
    rows = []
    for cell in cl:
        k = key(cell)
        if k not in by or not by[k]["real"] or not by[k]["null"]:
            continue
        f, a = by[k], arch.get(k)
        row = dict(key=k, part=cell["part"], test=cell["test"], tool=cell["tool"], circuit=cell["circuit"], oracle=cell["oracle"],
                   T=med(f["real"]), F=med(f["null"]), G=f["G"], n=len(f["real"]))
        if a and a["real"] and a["null"]:
            row.update(aT=med(a["real"]), aF=med(a["null"]), aG=a["G"])
        rows.append(row)
    return rows


def per_mut_ms(T, F, G):
    return None if not G else max(T - F, 0.0) / G * 1000.0


def aggregate(rows):
    g = collections.OrderedDict()
    for r in rows:
        k = (("X.3 " + r["test"]) if r["part"] == "A" else "Y.2 MQT Bench/QFT", r["tool"], r["oracle"] if r["part"] == "A" else "")
        a = g.setdefault(k, dict(cells=0, T=0.0, F=0.0, G=0, aT=0.0, aF=0.0, aG=0, a_cells=0))
        a["cells"] += 1
        a["T"] += r["T"]
        a["F"] += r["F"]
        a["G"] += r["G"] or 0
        if "aT" in r:
            a["a_cells"] += 1
            a["aT"] += r["aT"]
            a["aF"] += r["aF"]
            a["aG"] += r["aG"] or 0
    out = []
    for (grp, tool, o), a in g.items():
        out.append(dict(group=grp, tool=tool, oracle=o, cells=a["cells"], T=round(a["T"], 2), F=round(a["F"], 2), G=a["G"], per_mut_ms=per_mut_ms(a["T"], a["F"], a["G"]),
                        archived=None if a["a_cells"] != a["cells"] else dict(T=round(a["aT"], 2), F=round(a["aF"], 2), G=a["aG"], per_mut_ms=per_mut_ms(a["aT"], a["aF"], a["aG"]))))
    return out


def claims(rows):
    """Part B: qtest faster than Muskit and QMutPy on each circuit, in total time and per generated mutant."""
    b = collections.defaultdict(dict)
    for r in rows:
        if r["part"] == "B":
            b[r["circuit"]][r["tool"]] = r
    out = []
    if not b:
        return out
    for what, f in (("total time T", lambda r: r["T"]), ("time per generated mutant (T - F) / G", lambda r: per_mut_ms(r["T"], r["F"], r["G"]))):
        bad = []
        for ci, d in b.items():
            if len(d) < 3:
                continue
            q = f(d["qtest"])
            for other in ("muskit", "qmutpy37"):
                v = f(d[other])
                if q is None or v is None or not q < v:
                    bad.append("%s vs %s" % (ci, other))
        out.append(dict(claim="Part B: qtest is faster than Muskit and than QMutPy on each circuit, by %s" % what, ok=not bad,
                        detail="all %d circuits" % len(b) if not bad else "not on: " + ", ".join(bad[:8])))
    return out


def run(root, pkg, quick=False, reps=None, log=print, resume=True):
    reps = reps or (1 if quick else 3)
    t = T(root, pkg, quick, reps)
    c = t.c
    for p in (c.PYQ, c.PYM, c.PY37):
        if not os.path.exists(p):
            raise SystemExit("missing interpreter: %s (see README, section Environments)" % p)
    cl = cells(t)
    ys = dict(struct=live.make_muskit_struct_scripts(c), y=y_scripts(t))
    rpath = os.path.join(t.out, "timing_runs.jsonl")
    done = {}
    if resume and os.path.exists(rpath):
        for l in open(rpath):
            r = json.loads(l)
            done[(r["key"], r["mode"], r["rep"])] = r
    elif os.path.exists(rpath):
        os.remove(rpath)
    env = power_state()
    log("  machine: %s | %s | battery status %s (2 = AC power)" % (env["cpu"], env["power_plan"], env["battery_status"]))
    if env["battery_status"] not in ("2", ""):
        log("  note: not on AC power; the times will be higher than on AC")
    t0 = time.time()
    order = [cell for cell in cl]
    total = len(order) * 2 * reps
    n = 0
    for rep in range(1, reps + 1):
        for cell in order:
            for mode in ("real", "null"):
                n += 1
                k = (key(cell), mode, rep)
                if k in done:
                    continue
                r = run_once(t, cell, mode, rep, ys)
                done[k] = r
                with open(rpath, "a") as f:
                    f.write(json.dumps(r) + "\n")
                log("  [%4d/%d] %-44s %-4s rep%d %8.2fs  %s" % (n, total, r["key"].replace("|", " ")[:44], mode, rep, r["seconds"], "ok" if r["ok"] else "COUNTS DIFFER %s vs %s" % (r["counts"], r["expected"])))
    recs = list(done.values())
    rows = summarize(t, recs, cl)
    problems = ["timing: %s %s rep %d: %s, expected %s" % (r["key"], r["mode"], r["rep"], r["counts"], r["expected"]) for r in recs if not r["ok"]]
    cl_claims = claims(rows)
    problems += ["timing claim failed: %s (%s)" % (x["claim"], x["detail"]) for x in cl_claims if not x["ok"]]
    return dict(scope="quick" if quick else "full", reps=reps, runs=len(recs), failed_runs=sum(not r["ok"] for r in recs), seconds=round(time.time() - t0),
                machine=env, groups=aggregate(rows), cells=rows, claims=cl_claims), problems
