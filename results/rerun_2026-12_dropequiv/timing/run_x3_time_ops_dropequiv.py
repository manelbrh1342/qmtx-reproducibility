"""X.3 protocol, qtest operator tests only, qtest imported from C:\\Users\\MANEL1\\Desktop\\qtest ONLY.
New copy of results/rerun_2026-11/x3_time/run_x3_time_ops.py reduced to tool=qtest, test=operator (nothing else edited).
Per circuit and oracle: real run (pytest bench/qtest_tests/test_<c>_operator_<o>.py) and null run (+ -p x3_null_qtest, zero mutants),
3 repetitions, whole-process wall clock. Real runs must reproduce the new saved counts (../operator/results.jsonl); null runs 0 mutants.
AC power read before every circuit (Win32_Battery.BatteryStatus == 2); High performance plan recorded.
Usage: python run_x3_time_ops_dropequiv.py <outdir name>"""
import datetime, json, os, re, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(BASE, "..", ".."))
QSRC = r"C:\Users\MANEL1\Desktop\qtest"
OUT = os.path.join(HERE, sys.argv[1])
PY = os.path.join(ROOT, "qtest", ".venv", "Scripts", "python.exe")
CIRCS = ["bell", "qrng", "ghz", "dj", "grover", "qft", "param", "shor", "vqc"]
env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONPATH=os.pathsep.join([QSRC, HERE, ROOT]))
exp = {(r["circuit"], r["kind"]): r["new"] for r in map(json.loads, open(os.path.join(BASE, "operator", "results.jsonl")))}

def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=60).stdout.strip()
def envrec():
    return dict(when=datetime.datetime.now().isoformat(timespec="seconds"), power_plan=sh(["powercfg", "/getactivescheme"]),
                battery=sh(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Battery).BatteryStatus"]),
                cpu=sh(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Processor).Name"]),
                qtest_src=QSRC, qtest_head=sh(["git", "-C", QSRC, "rev-parse", "HEAD"]), qtest_status=sh(["git", "-C", QSRC, "status", "--short"]),
                comparison_head=sh(["git", "-C", ROOT, "rev-parse", "HEAD"]))
def g(p, t):
    m = re.search(p, t, re.M); return int(m.group(1)) if m else None

# preflight in the exact environment of the runs
imp = subprocess.run([PY, "-c", "import qtest;print(qtest.__file__)"], cwd=ROOT, env=env, capture_output=True, text=True).stdout.strip()
assert os.path.normcase(imp).startswith(os.path.normcase(QSRC)), imp
os.makedirs(os.path.join(OUT, "qtest"), exist_ok=True)
e = envrec(); e["qtest_file"] = imp
assert "High performance" in e["power_plan"] and e["battery"] == "2", e
open(os.path.join(OUT, "env.json"), "a").write(json.dumps(e) + "\n")
log = os.path.join(OUT, "runs.jsonl"); bad = []
for rep in (1, 2, 3):
    for c in CIRCS:
        power = envrec()["battery"]
        if power != "2":
            bad.append(dict(rep=rep, circuit=c, battery=power)); print("NOT ON AC POWER", rep, c, power, flush=True)
        for o in ("strong", "weak"):
            for mode in ("real", "null"):
                fn = "%s_operator_%s_%s%s.txt" % (c, o, mode, "" if rep == 1 else ".rep%d" % rep)
                p = os.path.join(OUT, "qtest", fn)
                cmd = [PY, "-m", "pytest", "bench/qtest_tests/test_%s_operator_%s.py" % (c, o), "-p", "no:cacheprovider", "-q"] + (["-p", "x3_null_qtest"] if mode == "null" else [])
                with open(p, "wb") as f:
                    t0 = time.perf_counter(); rc = subprocess.run(cmd, cwd=ROOT, env=env, stdout=f, stderr=subprocess.STDOUT, timeout=1800).returncode; secs = time.perf_counter() - t0
                t = open(p, encoding="utf-8", errors="replace").read()
                got = dict(generated=g(r"Total Generated\s*:\s*(\d+)", t), filtered=g(r"Filtered Out \(Pre-Oracle\)\s*:\s*(\d+)", t),
                           executed=g(r"Executed Mutants\s*:\s*(\d+)", t), killed=g(r"Killed Mutants\s*:\s*(\d+)", t))
                x = exp[(c, o)]
                want = {"generated": 0} if mode == "null" else dict(generated=x["generated"], filtered=x["filtered"], executed=x["executed"], killed=x["killed"])
                ok = rc == 0 and all(got.get(k) == v for k, v in want.items())
                rec = dict(tool="qtest", test="operator", circuit=c, oracle=o, mode=mode, rep=rep, rc=[rc], battery=power, seconds=round(secs, 3),
                           counts=got, expected=want, ok=ok, file=os.path.relpath(p, ROOT).replace("\\", "/"))
                open(log, "a").write(json.dumps(rec) + "\n"); print(rec, flush=True)
                if not ok: bad.append(rec)
print("CHECK FAILURES:", len(bad))
for r in bad: print(r)
