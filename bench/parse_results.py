"""Build results/<tool>.csv from the raw files in results/<tool>/ (every number comes from a saved raw file).
Metric definitions (same for all tools):
  generated  : mutants the tool produced
  incompetent: mutants the tool could not build or evaluate (Muskit errored, QMutPy incompetent)
  executed   : mutants on which the developer test (or QCRMut's own oracle) was evaluated
  killed     : executed mutants judged wrong (QMutPy: killed + timeout, as in MutPy's own score)
  raw_score  = killed / generated        eff_score = killed / executed
  median_s   : median wall-clock of the repeated runs (one run for big circuits), start of process to exit
"""
import sys, os, re, json, csv, statistics
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from bench.spec import SMALL_ORDER, CIRCUITS, n_qubits

COLS = ["tool", "circuit", "qubits", "test", "status", "limit", "runs", "median_s", "generated", "incompetent", "executed",
        "killed", "survived", "timeouts", "raw_score", "eff_score", "filtered", "filtered_by_reason", "copied_twins",
        "sampled", "range_lo", "range_hi", "est_total_s", "est_test_runs", "est_per_run_s", "est_prep_s", "error", "file"]


def num(rx, text, cast=int):
    m = re.search(rx, text)
    return cast(m.group(1)) if m else None


def parse_qtest(t):
    d = {}
    d["generated"] = num(r"Total Generated\s*:\s*(\d+)", t)
    d["filtered"] = num(r"Filtered Out \(Pre-Oracle\)\s*:\s*(\d+)", t)
    reasons = re.findall(r"^\s+- (\w+)\s*:\s*(\d+)\s*$", t.split("Executed Mutants")[0], re.M)
    d["filtered_by_reason"] = ";".join("%s=%s" % r for r in reasons)
    d["executed"] = num(r"Executed Mutants\s*:\s*(\d+)", t)
    d["copied_twins"] = num(r"Verdicts Copied \(twins\)\s*:\s*(\d+)", t)
    d["killed"] = num(r"Killed Mutants\s*:\s*(\d+)", t)
    d["survived"] = num(r"Survived Mutants\s*:\s*(\d+)", t)
    d["incompetent"] = 0
    m = re.search(r"Effective Mutation Score\s*:\s*([\d.]+)% \((\d+) / (\d+)\)", t)
    if m:
        d["eff_from_file"] = float(m.group(1)); d["eff_den"] = int(m.group(3))
    m = re.search(r"Raw Mutation Score\s*:\s*([\d.]+)% \((\d+) / (\d+)\)", t)
    if m:
        d["raw_from_file"] = float(m.group(1))
    m = re.search(r"Sampled\s*:\s*(\d+) of (\d+)", t)
    if m:
        d["sampled"] = int(m.group(1))
    m = re.search(r"Effective Score Range \(95%\)\s*:\s*([\d.]+)% to ([\d.]+)%", t)
    if m:
        d["range_lo"], d["range_hi"] = float(m.group(1)), float(m.group(2))
    d["est_test_runs"] = num(r"Test Runs Needed \(twins\)\s*:\s*(\d+)", t)
    m = re.search(r"Timed Sample\s*:\s*\d+ test runs, ([\d.]+) s each", t)
    if m:
        d["est_per_run_s"] = float(m.group(1))
    m = re.search(r"Preparation \(gen \+ filter\)\s*:\s*([\d.]+) s", t)
    if m:
        d["est_prep_s"] = float(m.group(1))
    m = re.search(r"Estimated Full Run\s*:\s*about ([\d.]+) (s|min|h)", t)
    if m:
        v = float(m.group(1)); d["est_total_s"] = v * {"s": 1, "min": 60, "h": 3600}[m.group(2)]
    return d


def parse_muskit(t):
    g = num(r"Generated\s*:\s*(\d+)", t)
    k = num(r"Killed\s*:\s*(\d+)", t)
    s = num(r"Survived\s*:\s*(\d+)", t)
    e = num(r"Errored\s*:\s*(\d+)", t)
    if g is None or k is None:
        return {}
    return dict(generated=g, killed=k, survived=s, incompetent=e, executed=k + s)


def parse_qmutpy(t):
    a = num(r"- all: (\d+)", t)
    if a is None:
        return {}
    k = num(r"- killed: (\d+)", t); s = num(r"- survived: (\d+)", t)
    i = num(r"- incompetent: (\d+)", t); to = num(r"- timeout: (\d+)", t)
    return dict(generated=a, killed=k + to, survived=s, incompetent=i, timeouts=to, executed=k + s + to)


def parse_qcrmut(t):
    g = num(r"Total mutants:\s+(\d+)", t)
    if g is None:
        return {}
    sc = num(r"Mutation score:\s+([\d.]+)%", t, float)
    kills = re.search(r"Kills by input:\s*\[([^\]]*)\]", t)
    k = sum(int(x) for x in kills.group(1).split(",") if x.strip()) if kills else None
    return dict(generated=g, killed=k, survived=g - k if k is not None else None, incompetent=0, executed=g)


PARSERS = dict(qtest=parse_qtest, muskit=parse_muskit, qmutpy=parse_qmutpy, qcrmut=parse_qcrmut)


def last_error(t):
    lines = [l.strip() for l in t.strip().splitlines() if l.strip()]
    errs = [l for l in lines if re.match(r"^(\w+\.)*\w*(Error|Exception)\b", l)]
    return (errs[-1] if errs else (lines[-1] if lines else ""))[:160]


def main(sub):
    base = sub.split("_")[0]
    log = os.path.join(ROOT, "results", sub, "runs.jsonl")
    recs = [json.loads(l) for l in open(log)]
    groups = {}
    for r in recs:
        groups.setdefault((r["circuit"], r["test"]), []).append(r)
    rows = []
    for c in SMALL_ORDER:
        for (cc, k), rs in groups.items():
            if cc != c:
                continue
            first = rs[0]
            row = dict(tool=sub, circuit=c, qubits=n_qubits(c), test=k, status=first["status"], runs=len(rs))
            if first["status"] in ("SKIPPED_AFTER_TIMEOUT", "NOT_RUN_TIME_LIMIT"):
                row["status"] = {"SKIPPED_AFTER_TIMEOUT": "skipped after timeout", "NOT_RUN_TIME_LIMIT": "not run (time limit)"}[first["status"]]
            else:
                row["file"] = first["file"]
                secs = [r["seconds"] for r in rs if r["status"] in ("finished", "crashed")]
                row["median_s"] = round(statistics.median(secs), 3) if secs else ""
                lim = first.get("timeout_s") or (1800 if first["status"] == "timeout" else None)
                row["limit"] = lim
                t = open(os.path.join(ROOT, first["file"]), encoding="utf-8", errors="replace").read()
                if first["status"] == "timeout":
                    row["status"] = "timeout"
                    row["median_s"] = ""
                else:
                    d = PARSERS[base](t)
                    row.update({k: v for k, v in d.items() if k in COLS})
                    if "eff_from_file" in d:
                        row["eff_score"] = d["eff_from_file"]
                    if "raw_from_file" in d:
                        row["raw_score"] = d["raw_from_file"]
                    if first["status"] == "crashed" or not d:
                        row["error"] = last_error(t)
                    if d.get("killed") is not None and d.get("generated") and "raw_from_file" not in d:
                        row["raw_score"] = round(100.0 * d["killed"] / d["generated"], 1)
                    if "estimated from sample" in t:
                        row["raw_score"] = "n/a (estimate)"
                    if d.get("killed") is not None and d.get("executed") and "eff_from_file" not in d:
                        row["eff_score"] = round(100.0 * d["killed"] / d["executed"], 1)
            rows.append(row)
    with open(os.path.join(ROOT, "results", sub + ".csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        for r in rows:
            w.writerow(r)
    print(sub, len(rows), "rows")


if __name__ == "__main__":
    for s in sys.argv[1:]:
        main(s)
