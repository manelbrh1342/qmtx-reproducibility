"""Re-run every mutant QMutPy reported as killed (Part A rerun_2026-11) and log
how the test failed: AssertionError (oracle rejected it) or another exception
(the mutant crashed). Usage: python rerun_qmutpy_kills.py <repo_root> <out.csv>"""
import sys, re, csv, traceback, importlib
from pathlib import Path

root = Path(sys.argv[1]); out = sys.argv[2]
sys.path.insert(0, str(root))
from bench import common  # noqa: E402

CIRCS = ["bell", "qrng", "ghz", "dj", "grover", "qft", "param", "vqc", "shor"]
hdr = re.compile(r"^\s+- \[#\s*(\d+)\] (\w+) ")
minus = re.compile(r"^-\s*(\d+): ?(.*)$")
plus = re.compile(r"^\+\s*(\d+): ?(.*)$")

rows = []
for c in CIRCS:
    src_lines = (root / "bench" / "circuits_src" / (c + ".py")).read_text().splitlines()
    for kind in ("weak", "strong"):
        f = root / "results" / "rerun_2026-11" / "partA" / "qmutpy" / ("%s_%s.txt" % (c, kind))
        num = op = None; mins = []; plus_ = []
        for line in f.read_text().splitlines():
            m = hdr.match(line)
            if m:
                num, op = int(m.group(1)), m.group(2); mins, plus_ = [], []
                continue
            m = minus.match(line)
            if m: mins.append((int(m.group(1)), m.group(2))); continue
            m = plus.match(line)
            if m: plus_.append((int(m.group(1)), m.group(2))); continue
            if "] killed by" in line:
                row = dict(circuit=c, oracle=kind, mutant=num, op=op,
                           change=" | ".join(p for _, p in plus_).strip())
                if len(mins) == 1 and len(plus_) == 1 and mins[0][0] == plus_[0][0]:
                    ln, new = plus_[0]
                    lines = list(src_lines); lines[ln - 1] = new
                    ns = {"__name__": "mut"}
                    try:
                        exec(compile("\n".join(lines), "mut_%s.py" % c, "exec"), ns)
                        common.check(c, kind, ns["build"]())
                        row["outcome"] = "PASSED (not killed on re-run)"
                    except AssertionError:
                        row["outcome"] = "AssertionError"
                    except Exception as e:
                        row["outcome"] = type(e).__name__
                        row["detail"] = str(e).splitlines()[0][:120] if str(e) else ""
                else:
                    row["outcome"] = "SKIPPED (not a single-line replacement)"
                rows.append(row)

with open(out, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=["circuit", "oracle", "mutant", "op", "change", "outcome", "detail"])
    w.writeheader(); w.writerows(rows)
from collections import Counter
for kind in ("weak", "strong"):
    print(kind, Counter(r["outcome"] for r in rows if r["oracle"] == kind))
    print("  non-assertion by circuit:", Counter(r["circuit"] for r in rows if r["oracle"] == kind and r["outcome"] != "AssertionError"))
