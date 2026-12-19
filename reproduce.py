#!/usr/bin/env python
"""Single entry point of the reproducibility package for chapter X.1 to Y.7 (qtest vs Muskit vs QMutPy).

    python setup_envs.py                       # once: creates ./envs (three tool environments)
    reproduce.bat                              # replay + live re-run (about 65 min)
    reproduce.bat --quick                      # replay + live re-run of Part A, Bell only (about 3 min)
    reproduce.bat --replay-only                # about 1.5 min, no tool is run
    reproduce.bat --live-only [--fresh]        # only the re-run of the tools
    reproduce.bat --timing                     # only the timing re-run of X.3 and Y.2 (hours; 3 repetitions)
    reproduce.bat --timing --quick             # timing re-run on Bell and 3 small MQT Bench circuits, 1 repetition (about 10 min)
(reproduce.bat is "envs\\qtest\\Scripts\\python.exe reproduce.py"; the script needs that interpreter because it has qtest, matplotlib and pymupdf.)

Stages
  preflight  checks the three environments, the qtest build, the chapter PDF and Chrome.
  replay     rebuilds all 17 pages of the chapter from the archived raw outputs (results/) with the page generators
             (results/rerun_2026-11/chapter/*), in a mirror tree under work/, and compares the text of every page with the published PDF.
  live       re-runs qtest, Muskit and QMutPy (fresh raw outputs under output/live) and compares counts with the archived ones.
  timing     (only with --timing) times every cell with the real and the zero-mutant command; writes
             output/REPORT_timing.md and output/summary_timing.json. Counts and orderings are judged, times are not compared for equality.
  report     writes output/REPORT.md and output/summary.json; the exit code is 0 only if nothing differs.
"""
import argparse, collections, hashlib, json, os, re, subprocess, sys, time

PKG = os.path.dirname(os.path.abspath(__file__))
ROOT = PKG   # standalone package: code, data and environments live in this one folder
sys.path.insert(0, os.path.join(PKG, "lib"))

CHAPTER_PDF = os.path.join(PKG, "inputs", "full_chapter_X1_Y7.pdf")
# Totals printed in the chapter (X.1 behavioural table). Each must also be present in the PDF text (checked below) so that a
# typing error here cannot go unnoticed. Strong/weak killed for qtest are sums over the 9 circuits.
CHAPTER_QTEST_BEH = dict(generated=2044, filtered=435, executed=1609)
CHAPTER_QTEST_KILLED = dict(strong=1609, weak=440)
# the row of the chapter table "oracle tool killed executed score" in which each killed total must appear
KILLED_ROW = {"strong": r"strong\s+qtest\s+%d\s+1609", "weak": r"weak\s+qtest\s+%d\s+1609"}


def sh(cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return (r.stdout + r.stderr).strip()


def preflight(log):
    info = dict(date=time.strftime("%Y-%m-%d %H:%M:%S"), python=sys.version.split()[0], platform=sys.platform)
    ok = True
    for tool, rel in (("qtest", "qtest"), ("muskit", "muskit"), ("qmutpy37", "qmutpy37")):
        py = os.path.join(ROOT, "envs", rel, "Scripts", "python.exe")
        if os.path.exists(py):
            sp = os.path.join(ROOT, "envs", rel, "Lib", "site-packages")
            pk = sorted(d[:-10] for d in os.listdir(sp) if d.endswith(".dist-info") and re.match(r"(?i)(qiskit|muskit|mutpy|numpy|pytest|qtest)", d))
            info[tool] = sh([py, "--version"]) + " | " + ", ".join(pk)
        else:
            info[tool] = "MISSING " + py
            ok = False
    # the qtest build that the environment imports: version and the wheel it was installed from
    qpy = os.path.join(ROOT, "envs", "qtest", "Scripts", "python.exe")
    qinfo = sh([qpy, "-c", "import qtest,importlib.metadata as m;print(qtest.__file__);print(m.version('qtest'))"],
               cwd=__import__("tempfile").gettempdir()).splitlines()
    info["qtest_imported_from"] = qinfo[-2] if len(qinfo) >= 2 else "NOT IMPORTABLE"
    info["qtest_version"] = qinfo[-1] if len(qinfo) >= 2 else ""
    if not info["qtest_imported_from"].lower().startswith(os.path.join(ROOT, "envs").lower()):
        ok = False
    import glob
    whl = sorted(glob.glob(os.path.join(ROOT, "qtest_wheel", "*.whl")))
    info["qtest_wheel_sha256"] = ", ".join("%s %s" % (os.path.basename(w), hashlib.sha256(open(w, "rb").read()).hexdigest()[:16]) for w in whl) or "none in qtest_wheel/"
    info["chapter_pdf_sha256"] = hashlib.sha256(open(CHAPTER_PDF, "rb").read()).hexdigest()
    try:
        import pymupdf, matplotlib
        info["pymupdf"], info["matplotlib"] = pymupdf.__version__, matplotlib.__version__
    except ImportError as e:
        info["missing_python_package"] = str(e)
        ok = False
    info["chrome"] = os.path.exists(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
    if not info["chrome"]:
        ok = False
    for k, v in info.items():
        log("  %-20s %s" % (k, v))
    return ok, info


def pdf_contains(nums):
    import pymupdf
    t = " ".join(p.get_text() for p in pymupdf.open(CHAPTER_PDF))
    return {n: bool(re.search(r"(?<![\d.])%s(?![\d])" % re.escape(str(n)), t)) for n in nums}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--replay-only", action="store_true")
    ap.add_argument("--live-only", action="store_true")
    ap.add_argument("--quick", action="store_true", help="live stage on Part A, Bell only")
    ap.add_argument("--fresh", action="store_true", help="ignore live results of an earlier interrupted run")
    ap.add_argument("--timing", action="store_true", help="only the timing re-run (X.3 and Y.2); with --quick: a small subset")
    ap.add_argument("--reps", type=int, default=None, help="repetitions per cell for --timing (default 3, with --quick 1)")
    a = ap.parse_args()
    out = os.path.join(PKG, "output")
    os.makedirs(out, exist_ok=True)
    logf = open(os.path.join(out, "run.log"), "a", encoding="utf-8")

    def log(s=""):
        print(s, flush=True)
        logf.write(s + "\n")
        logf.flush()

    t0 = time.time()
    log("== preflight")
    ok, info = preflight(log)
    summary = dict(info=info)
    if not ok:
        log("preflight FAILED: see README, section 3 (Environments)")
        sys.exit(2)
    problems = []
    if a.timing:
        import timing
        log("== timing: real and zero-mutant runs of every cell (%s scope)" % ("quick" if a.quick else "full"))
        tsum, tprob = timing.run(ROOT, PKG, a.quick, a.reps, log, resume=not a.fresh)
        summary["timing"] = tsum
        problems += tprob
        summary["problems"] = problems
        summary["seconds"] = round(time.time() - t0)
        json.dump(summary, open(os.path.join(out, "summary_timing.json"), "w"), indent=1)
        import report
        report.write(PKG, summary, "REPORT_timing.md")
        log("== done in %d s; %d problem(s). See output/REPORT_timing.md" % (time.time() - t0, len(problems)))
        for p in problems[:30]:
            log("   - " + p)
        sys.exit(1 if problems else 0)
    if not a.live_only:
        import replay
        log("== replay: rebuild the chapter from the archived raw outputs")
        res = replay.run(ROOT, PKG, log)
        bad_steps = [s["step"] for s in res["steps"] if not s["ok"]]
        bad_pages = [p["page"] for p in res["pages"] if not p["identical_text"]]
        summary["replay"] = dict(steps_failed=bad_steps, pages_total=len(res["pages"]), pages_different=bad_pages,
                                 differences=[p for p in res["pages"] if not p["identical_text"]])
        log("  replay: %d of %d pages have text identical to the published PDF; failed steps: %s" % (
            len(res["pages"]) - len(bad_pages), len(res["pages"]), bad_steps or "none"))
        problems += ["replay step failed: %s" % s for s in bad_steps] + ["replay page %d differs" % p for p in bad_pages]
    if not a.replay_only:
        import live
        scope = "quick" if a.quick else "full"
        log("== live: re-run the tools (%s scope), compare with the archived raw counts" % scope)
        rows, secs = live.run(ROOT, PKG, scope, log, resume=not a.fresh)
        cnt = collections.Counter((r["group"], r["tool"], r["verdict"]) for r in rows)
        summary["live"] = dict(scope=scope, jobs=len(rows), seconds=round(secs), by_group_tool_verdict={"|".join(k): v for k, v in cnt.items()})
        summary["live_rows"] = rows
        # chapter-level check for qtest (deterministic): sum the fresh behavioural counts over the 9 circuits
        if scope == "full":
            tot = collections.defaultdict(int)
            for r in rows:
                if r["id"].startswith("A-beh|qtest|") and r.get("fresh"):
                    k = r["id"].split("|")[-1]
                    for f in ("generated", "filtered", "executed"):
                        if k == "strong":
                            tot[f] += r["fresh"][f]
                    tot["killed_" + k] += r["fresh"]["killed"]
            chk = {}
            pres = pdf_contains(list(CHAPTER_QTEST_BEH.values()))
            import pymupdf
            ptxt = " ".join(pg.get_text() for pg in pymupdf.open(CHAPTER_PDF))
            pres.update({v: bool(re.search(KILLED_ROW[k] % v, ptxt)) for k, v in CHAPTER_QTEST_KILLED.items()})
            for f, v in CHAPTER_QTEST_BEH.items():
                chk["qtest %s" % f] = dict(chapter=v, in_pdf=pres[v], fresh=tot[f], match=tot[f] == v)
            for k, v in CHAPTER_QTEST_KILLED.items():
                chk["qtest killed %s" % k] = dict(chapter=v, in_pdf=pres[v], fresh=tot["killed_" + k], match=tot["killed_" + k] == v)
            summary["chapter_totals_qtest"] = chk
            problems += ["chapter total differs: " + k for k, v in chk.items() if not (v["match"] and v["in_pdf"])]
        problems += ["live: %s %s" % (r["id"], r["verdict"]) for r in rows if r["verdict"] not in ("MATCH",)]
    summary["problems"] = problems
    summary["seconds"] = round(time.time() - t0)
    json.dump(summary, open(os.path.join(out, "summary.json"), "w"), indent=1)
    import report
    report.write(PKG, summary)
    log("== done in %d s; %d problem(s). See output/REPORT.md" % (time.time() - t0, len(problems)))
    for p in problems[:30]:
        log("   - " + p)
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
