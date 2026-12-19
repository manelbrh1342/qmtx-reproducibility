"""Why QMutPy classes mutants incompetent: re-run QMutPy (same operators as bench/run_tool.py, weak tests)
with MutPy's incompetent hooks replaced by a recorder, and count the exception behind each incompetent mutant.
Run with the QMutPy env from the repo root:
  qmutpy/.venv/Scripts/python.exe results/rerun_2026-11/chapter/x1_page/scripts/qmutpy_incompetent_causes.py <out.json>"""
import sys, json, collections, io, contextlib
from mutpy import controller, commandline

out = sys.argv[1]
res = {}
cur = collections.Counter()


def at_build(self, duration, exception, tests_run):        # mutant module could not be created
    cur["%s: %s" % ("building the mutant", str(exception)[:90])] += 1


def at_test(self, result, duration):                         # a test raised TypeError
    cur["%s: %s" % ("running the test", repr(result.exception[1])[:90])] += 1
    self.score.inc_incompetent()


controller.MutationController.notify_incompetent = at_build
controller.MutationController.update_incompetent_mutant = at_test
for c in ["bell", "qrng", "ghz", "dj", "grover", "qft", "param", "vqc", "shor"]:
    cur = collections.Counter()
    argv = ["mut.py", "--target", "bench.circuits_src." + c, "--unit-test", "bench.qmutpy_tests.test_%s_weak" % c,
            "--operator", "QGD", "QGI", "QGR", "QMD", "QMI", "-q"]
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            sys.argv = argv
            commandline.main(argv)
        except SystemExit:
            pass
    res[c] = dict(cur)
tot = collections.Counter()
for d in res.values():
    tot.update(d)
res["TOTAL"] = dict(tot)
json.dump(res, open(out, "w"), indent=1)
for k, v in tot.most_common():
    print(v, k)
