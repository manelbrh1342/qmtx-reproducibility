"""qtest-only rerun after drop_equivalent (operator tests) + operator diagnosis fix. qtest is imported from Desktop\\qtest ONLY.
New file; nothing else is edited. Output under results/rerun_2026-12_dropequiv/.
  python run_dropequiv.py preflight | operator | beh | struct | b08 | all
One run per cell, no timing, --qtest-json (output only)."""
import json, os, re, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
QSRC = r"C:\Users\MANEL1\Desktop\qtest"
PYQ = os.path.join(ROOT, "qtest", ".venv", "Scripts", "python.exe")
R11 = os.path.join(ROOT, "results", "rerun_2026-11")
PKG = os.path.join(R11, "partA_structural", "pkg")
CIRCS = ["bell", "qrng", "ghz", "dj", "grover", "qft", "param", "shor", "vqc"]
ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONPATH=QSRC + os.pathsep + ROOT)
ENV_S = dict(ENV, PYTHONPATH=QSRC + os.pathsep + ROOT + os.pathsep + PKG)
for k in ("QTEST_SRC",):
    ENV[k] = QSRC; ENV_S[k] = QSRC


def sh(cmd, cwd):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True).stdout.strip()


def preflight():
    import tempfile
    out = subprocess.run([PYQ, "-c", "import qtest,os;print(qtest.__file__);print(os.getcwd())"], cwd=ROOT, env=ENV, capture_output=True, text=True).stdout.split("\n")
    info = dict(qtest_file=out[0].strip(), cwd=out[1].strip(), head=sh(["git", "-C", QSRC, "rev-parse", "HEAD"], ROOT),
                log=sh(["git", "-C", QSRC, "log", "--oneline", "-3"], ROOT), status=sh(["git", "-C", QSRC, "status", "--short"], ROOT), python=PYQ)
    print(json.dumps(info, indent=1))
    open(os.path.join(HERE, "preflight.json"), "w").write(json.dumps(info, indent=1))
    assert os.path.normcase(info["qtest_file"]).startswith(os.path.normcase(QSRC)), "qtest is not imported from Desktop\\qtest"
    assert not os.path.normcase(info["cwd"]).startswith(os.path.normcase(QSRC))
    return info


def run(cmd, log, env, timeout=1800):
    t0 = time.perf_counter()
    with open(log, "wb") as f:
        p = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=f, stderr=subprocess.STDOUT)
        try:
            rc = p.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True); p.wait(); rc = "timeout"
    return rc, round(time.perf_counter() - t0, 2)


def parse_json(js):
    """Sum over the entries of one --qtest-json file."""
    d = json.load(open(js, encoding="utf-8"))
    agg = dict(generated=0, filtered=0, reasons={}, executed=0, killed=0, twins=0, survivors=[], kinds=set())
    for v in d.values():
        agg["generated"] += v["total_generated"]; agg["filtered"] += v["filtered_out"]
        for k, n in (v.get("excluded_breakdown") or {}).items():
            agg["reasons"][k] = agg["reasons"].get(k, 0) + n
        agg["executed"] += v["executed"]; agg["killed"] += v["killed"]; agg["twins"] += v.get("twins_copied") or 0
        agg["survivors"] += v.get("survived") or []; agg["kinds"].add(v.get("test_kind"))
    agg["kinds"] = sorted(agg["kinds"])
    return agg


def parse_txt(path):
    """Old results (text summary), summed over every test entry in the file."""
    t = open(path, encoding="utf-8", errors="replace").read()
    g = lambda pat: sum(int(x) for x in re.findall(pat, t))
    reasons = {}
    for name, n in re.findall(r"^\s+- (\w+)\s*:\s*(\d+)\s*$", t, re.M):
        if name in ("duplicate", "equivalent_circuit", "equivalent", "equivalent_mutant"):
            reasons[name] = reasons.get(name, 0) + int(n)
    return dict(generated=g(r"Total Generated\s*:\s*(\d+)"), filtered=g(r"Filtered Out \(Pre-Oracle\)\s*:\s*(\d+)"),
                executed=g(r"Executed Mutants\s*:\s*(\d+)"), killed=g(r"Killed Mutants\s*:\s*(\d+)"),
                twins=g(r"Verdicts Copied \(twins\)\s*:\s*(\d+)"), reasons=reasons)


def parse_old_json(js):
    return parse_json(js)


def stage(name):
    os.makedirs(os.path.join(HERE, name), exist_ok=True)
    rows = []
    cells = []
    if name == "operator":
        cells = [(c, k, "bench/qtest_tests/test_%s_operator_%s.py" % (c, k), ENV,
                  os.path.join(R11, "partA_operator", "qtest_diagfix", "%s_operator_%s.txt" % (c, k))) for c in CIRCS for k in ("strong", "weak")]
    elif name == "beh":
        cells = [(c, k, "bench/qtest_tests/test_%s_%s.py" % (c, k), ENV,
                  os.path.join(R11, "partA", "qtest", "%s_%s.txt" % (c, k))) for c in CIRCS for k in ("strong", "weak")]
    elif name == "struct":
        cells = [(c, v, "results/rerun_2026-11/partA_structural/pkg/as_tests/test_%s_structural_%s.py" % (c, v), ENV_S,
                  os.path.join(R11, "partA_structural", "raw", "qtest", "%s_structural_%s.json" % (c, v))) for c in CIRCS for v in ("loose", "exact")]
    elif name == "b08":
        cells = [("b08", "operator", "tests/benchmarks/test_bugs4q_b08.py", ENV, os.path.join(R11, "partB", "b4", "b08.json"))]
    for c, k, test, env, oldp in cells:
        tag = "%s_%s" % (c, k)
        log = os.path.join(HERE, name, tag + ".txt"); js = os.path.join(HERE, name, tag + ".json")
        extra = []
        if name == "b08":
            for line in open(os.path.join(ROOT, test), encoding="utf-8"):
                if line.startswith("# qtest-args:"):
                    extra = line.split(":", 1)[1].split()
        rc, secs = run([PYQ, "-m", "pytest", test, "-p", "no:cacheprovider", "-q", "--qtest-json", js] + extra, log, env)
        new = parse_json(js) if os.path.exists(js) else None
        if os.path.exists(oldp):
            old = parse_json(oldp) if oldp.endswith(".json") else parse_txt(oldp)
        else:
            old = None
        rec = dict(stage=name, circuit=c, kind=k, rc=rc, seconds=secs, new=new, old=old, test=test)
        rows.append(rec)
        open(os.path.join(HERE, name, "results.jsonl"), "a").write(json.dumps(rec, default=list) + "\n")
        n = new or {}
        print(name, c, k, "rc", rc, "gen", n.get("generated"), "filt", n.get("filtered"), n.get("reasons"), "exe", n.get("executed"), "kill", n.get("killed"), "twins", n.get("twins"),
              "| old filt", (old or {}).get("filtered"), "exe", (old or {}).get("executed"), "kill", (old or {}).get("killed"), flush=True)
    return rows


if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else "all"
    preflight()
    if a == "preflight":
        sys.exit(0)
    for s in (["operator", "beh", "struct", "b08"] if a == "all" else [a]):
        stage(s)
    print("DONE", flush=True)
