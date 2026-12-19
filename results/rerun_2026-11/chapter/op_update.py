"""Where the chapter pages read qtest's Part A OPERATOR results from after the drop_equivalent change (rerun of 2026-12-18,
Desktop\\qtest commit 12f8601). Everything else (Muskit, QMutPy, qtest behavioural and structural) still comes from the November data.
  counts   : results/rerun_2026-12_dropequiv/operator/<c>_operator_<k>.txt   (same format as partA_operator/qtest_diagfix)
  timing   : results/rerun_2026-12_dropequiv/timing/runs_ops_de, runs_ops_de_s2 (qtest operator only, X.3 protocol, 3 runs each);
             they replace the qtest operator runs of x3_time/runs_ops and runs_ops_s2 (session 1 -> runs_ops, session 2 -> runs_ops_s2)
  profile  : results/rerun_2026-12_dropequiv/timing/qtest_profile_operator.jsonl (replaces the operator rows of x3_time/qtest_profile.jsonl)"""
import json, os
CH = os.path.dirname(os.path.abspath(__file__))
R12 = os.path.abspath(os.path.join(CH, "..", "..", "rerun_2026-12_dropequiv"))
OPDIR = os.path.join(R12, "operator")
TIMING = os.path.join(R12, "timing")
NEW_SESSION = {"runs_ops": "runs_ops_de", "runs_ops_s2": "runs_ops_de_s2"}      # old session folder -> new qtest operator folder
PROFILE = os.path.join(TIMING, "qtest_profile_operator.jsonl")
DATE_NEW, DATE_OLD = "2026-12-18", "2026-12-08"        # qtest operator rows / Muskit and QMutPy operator rows


def op_txt(c, k):
    return os.path.join(OPDIR, "%s_%s.txt" % (c, k))


def new_runs(old_folder):
    return [json.loads(l) for l in open(os.path.join(TIMING, NEW_SESSION[old_folder], "runs.jsonl"))]


def new_env(old_folder):
    e = [json.loads(l) for l in open(os.path.join(TIMING, NEW_SESSION[old_folder], "env.json"))]
    assert len(e) == 1
    return e[0]
BYCAT_NEW = os.path.join(R12, "by_category_op_qtest.json")     # by_category.py rows for qtest, operator test, after drop_equivalent
OBG_NEW = os.path.join(R12, "op_by_gate.json")                  # op_by_gate.py, after drop_equivalent
