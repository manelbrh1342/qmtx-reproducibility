"""Writes output/REPORT.md from summary.json (plain facts of this run; interpretation lives in the README)."""
import os, collections


def _fmt(x, nd=1):
    return "-" if x is None else ("%.*f" % (nd, x))


def write(pkg, s, name="REPORT.md"):
    L = ["# Reproduction report", "", "Run: %s" % s["info"]["date"], ""]
    L += ["## Environment of this run", ""] + ["- %s: %s" % (k, v) for k, v in s["info"].items()] + [""]
    if "replay" in s:
        r = s["replay"]
        L += ["## Replay (chapter rebuilt from archived raw outputs)", "",
              "- pages with text identical to the published PDF: %d of %d" % (r["pages_total"] - len(r["pages_different"]), r["pages_total"]),
              "- generator steps that failed: %s" % (r["steps_failed"] or "none"), ""]
        for d in r["differences"]:
            L.append("- page %d differs: %s" % (d["page"], d["first_difference"]))
        L.append("")
    if "live" in s:
        l = s["live"]
        L += ["## Live re-run (scope: %s, %d runs, %d s)" % (l["scope"], l["jobs"], l["seconds"]), "",
              "| group | tool | MATCH | DIFFERS | other |", "|---|---|---|---|---|"]
        agg = collections.defaultdict(lambda: collections.Counter())
        for k, v in l["by_group_tool_verdict"].items():
            g, t, ver = k.split("|")
            agg[(g, t)][ver if ver in ("MATCH", "DIFFERS") else "other"] += v
        for (g, t), c in sorted(agg.items()):
            L.append("| %s | %s | %d | %d | %d |" % (g, t, c["MATCH"], c["DIFFERS"], c["other"]))
        L += ["", "MATCH = the deterministic counts (generated, filtered, executed, killed for qtest; generated and invalid for Muskit and QMutPy) "
              "equal the archived ones. Kill counts of Muskit and QMutPy depend on random choices and are shown, not judged (see the detail column below).", ""]
        if "chapter_totals_qtest" in s:
            L += ["### Chapter totals for qtest (behavioural tests, sum over the 9 circuits)", "", "| quantity | chapter | in published PDF | fresh run | match |", "|---|---|---|---|---|"]
            for k, v in s["chapter_totals_qtest"].items():
                L.append("| %s | %s | %s | %s | %s |" % (k, v["chapter"], v["in_pdf"], v["fresh"], v["match"]))
            L.append("")
        L += ["### Every run", "", "| id | verdict | seconds | detail |", "|---|---|---|---|"]
        for r in s["live_rows"]:
            L.append("| %s | %s | %.1f | %s |" % (r["id"], r["verdict"], r["seconds"], r["detail"].replace("|", "/")))
        L.append("")
    if "timing" in s:
        t = s["timing"]
        m = t["machine"]
        L += ["## Timing re-run (scope: %s, %d repetition(s), %d runs, %d s)" % (t["scope"], t["reps"], t["runs"], t["seconds"]), "",
              "Machine: %s; %s; battery status %s (2 = AC power)." % (m["cpu"], m["power_plan"], m["battery_status"]), "",
              "Judged: every real run reproduces the deterministic mutant counts, every null run reports 0 mutants (%d of %d runs failed that check), "
              "and the claims below. Times are medians over the repetitions and are **not** compared for equality: they depend on the machine, "
              "and the compiled qtest of this package is faster than the build that made the archived qtest times. T = real run, F = zero-mutant run, "
              "G = mutants generated, ms/mut = (T - F) / G." % (t["failed_runs"], t["runs"]), ""]
        L += ["### Claims", "", "| claim | holds | detail |", "|---|---|---|"]
        for c in t["claims"] or []:
            L.append("| %s | %s | %s |" % (c["claim"], "yes" if c["ok"] else "NO", c["detail"]))
        if not t["claims"]:
            L.append("| (no Part B cells in this scope) | | |")
        L += ["", "### Sums per group (fresh, then archived medians of the original runs on the same cells)", "",
              "| group | tool | oracle | cells | T s | F s | G | ms/mut | archived T s | archived F s | archived ms/mut |", "|---|---|---|---|---|---|---|---|---|---|---|"]
        for g in t["groups"]:
            a = g["archived"]
            L.append("| %s | %s | %s | %d | %.1f | %.1f | %d | %s | %s | %s | %s |" % (
                g["group"], g["tool"], g["oracle"], g["cells"], g["T"], g["F"], g["G"], _fmt(g["per_mut_ms"]),
                _fmt(a and a["T"]), _fmt(a and a["F"]), _fmt(a and a["per_mut_ms"])))
        L += ["", "### Every cell", "", "| cell | T s | F s | G | ms/mut | archived T s | archived F s | archived G |", "|---|---|---|---|---|---|---|---|"]
        for r in t["cells"]:
            L.append("| %s | %.2f | %.2f | %s | %s | %s | %s | %s |" % (r["key"].replace("|", " "), r["T"], r["F"], r["G"],
                                                                   _fmt(None if not r["G"] else max(r["T"] - r["F"], 0) / r["G"] * 1000),
                                                                   _fmt(r.get("aT"), 2), _fmt(r.get("aF"), 2), r.get("aG", "-")))
        L.append("")
    L += ["## Problems", ""] + (["- " + p for p in s["problems"]] if s["problems"] else ["none"])
    open(os.path.join(pkg, "output", name), "w", encoding="utf-8").write("\n".join(L) + "\n")
