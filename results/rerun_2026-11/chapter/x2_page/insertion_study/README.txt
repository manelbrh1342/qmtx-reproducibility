Comparison of qtest's, Muskit's and QMutPy's insertion mutants, place by place, on the 9 circuits and the 4 oracles
(behavioural strong/weak, operator strong/weak).
step1_muskit.py  (Muskit env): regenerates Muskit's seed-0 insertion mutants and records each inserted gate -> muskit_add.json
step2_compare.py (qtest env):  rebuilds them, checks they reproduce Muskit's saved verdicts, compares with qtest's insertions
step2_compare.py, step2_output.txt: the earlier two-tool version (qtest, Muskit)
step3_qmutpy.py  (qmutpy37 env): rebuilds QMutPy's executed insertions (both runs) from MutPy's diffs -> qmutpy_add.json
step4_compare.py (qtest env):  three-tool comparison -> step4_output.txt, step4_summary.json (read by make_x2_page.py)
Usage (repo root): muskit env: python step1_muskit.py . <work_dir> <this_dir>/muskit_add.json
  qmutpy37 env: python step3_qmutpy.py . <this_dir>/qmutpy_add.json
  qtest env: python step4_compare.py . <this_dir> > <this_dir>/step4_output.txt
