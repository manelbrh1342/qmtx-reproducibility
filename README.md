# Reproducibility package: qmtx vs Muskit vs QMutPy (Section 4 of the paper)

This package regenerates the results of the experimental section (qmtx compared with Muskit and QMutPy on the same circuits and the same tests), checks them against the published numbers, and states what it does not re-measure. It is self-contained: everything it needs is in this folder, apart from Windows, Google Chrome, Python and internet access for the first setup.

**Names.** qmtx is the name of the tool in the paper. In this package the compiled build, its Python module and the names of folders, files and options still carry its earlier name qtest (`qtest_wheel/`, `envs/qtest`, `bench/qtest_tests/`, `--qtest-json`, `import qtest`), and so do the archived raw outputs and the chapter PDF used by the replay, which was typeset before the renaming. qmtx and qtest are the same tool.

```
python setup_envs.py          # once: builds the three tool environments in ./envs
reproduce.bat                 # replay + live re-run, writes output/REPORT.md
```

`reproduce.bat` is `envs\qtest\Scripts\python.exe reproduce.py`. The exit code is 0 only if nothing differs.

## 1. What the package does

| stage | what it does | time on the original laptop |
|---|---|---|
| preflight | checks the three environments, the qmtx build, the chapter PDF, Chrome | seconds |
| **replay** | rebuilds the 17 pages of the chapter from the archived raw outputs of the tools (`results/`) with the page generators (`results/rerun_2026-11/chapter/*`), then compares the text of every rebuilt page with the published PDF (`inputs/full_chapter_X1_Y7.pdf`) | about 1.5 min |
| **live** | runs qmtx, Muskit and QMutPy again on the chapter's circuits (292 runs), writes fresh raw outputs to `output/live/`, and compares the counts with the archived raw outputs | about 75 min |
| **timing** (only with `--timing`) | times every cell of the timing tables (Sections 4.2.3, 4.3.2 and 4.3.3) with its normal command and with a zero-mutant command, checks the mutant counts, and compares the order of the tools; writes `output/REPORT_timing.md` | about 3.5 hours (3 repetitions), about 1.2 hours with `--reps 1`, about 5 min with `--quick` |
| report | writes `output/REPORT.md` and `output/summary.json` | seconds |

Open a Command Prompt in this folder and type one of the following commands (all of them write `output/REPORT.md`):

| what you want | command | time |
|---|---|---|
| everything except the timing: replay plus the full live re-run | `reproduce.bat` | about 75 min |
| quick check that the package works (replay plus the live re-run of the Bell circuit only) | `reproduce.bat --quick` | about 3 min |
| only rebuild the chapter pages and compare them with the PDF | `reproduce.bat --replay-only` | about 1 min |
| only the live re-run of the three tools | `reproduce.bat --live-only` | about 75 min |
| start the live re-run from zero, ignoring an earlier interrupted run (without this, an interrupted run resumes where it stopped) | `reproduce.bat --fresh` | about 75 min |
| the timing re-run, small subset (Bell and three small MQT Bench circuits, 1 repetition) | `reproduce.bat --timing --quick` | about 5 min |
| the full timing re-run (every cell of the timing tables, 3 repetitions, as in the paper) | `reproduce.bat --timing` | about 3.5 hours |
| the full timing re-run with 1 repetition per cell | `reproduce.bat --timing --reps 1` | about 1.2 hours |

The first command line, `python setup_envs.py`, must have been run once before any of them.

## 2. Folder layout

| folder or file | content |
|---|---|
| `setup_envs.py`, `environments/` | creates `envs/` (Python 3.13 for qmtx, 3.10 for Muskit, 3.7.9 for QMutPy) from the exact package versions of the chapter |
| `qtest_wheel/` | the compiled qmtx build used for all qmtx results (see section 7) |
| `vendor/` | QMutPy (the MutPy fork `danielfobooss/mutpy`, commit `9c902b3`, Apache 2.0) and `astmonkey` 0.3.6 |
| `bench/`, `circuits/` | the nine small circuits of Part A and the test code (strong and weak oracle, operator, structural) written for qmtx, Muskit and QMutPy |
| `tests/`, `benchmarks/` | Part B: 41 MQT Bench circuits (3 to 5 qubits), QFT at 6, 8 and 12 qubits, six Bugs4Q pairs, with their tests for the three tools |
| `results/` | the archived raw outputs of the tools that the chapter is built from (read-only reference data). The page generators expect this path |
| `inputs/` | the published chapter PDF that the replay is compared with |
| `lib/`, `reproduce.py` | the replay and live stages and the report |
| `MANIFEST.sha256` | SHA-256 of every file of the package except `envs/`, `work/`, `output/` and `muskit/` (created by a run), to detect accidental changes |
| `output/` | everything a run writes: `REPORT.md`, `summary.json`, `live/` (fresh raw outputs), `replay/` (rebuilt pages and chapter PDF). Created by the run |
| `work/` | temporary files of a run (mirror tree, Muskit mutants). Deleted and rebuilt as needed |

The scripts under `results/**/scripts/` and the drivers `run_*.py` are the ones that produced the archived raw data on which the chapter's numbers are based. They are included so that the origin of every number can be inspected. The package does not run them directly (`lib/live.py` and `lib/timing.py` re-run the tools with the same commands), and they keep the file paths of the machine where the data were produced.

### Licences

The package has several licences, listed in `LICENSING.md` and assigned file by file in `REUSE.toml`; the texts are in `LICENSES/`. In short: the code written for the package is MIT (`LICENSE`), the archived results are CC BY 4.0, the paper text in `inputs/` is all rights reserved, the compiled qmtx build in `qtest_wheel/` is under its own licence (`qtest_wheel/LICENSE-qmtx.txt`: use to verify and report on the paper's results, redistribution only unchanged and as part of this package, no reverse engineering beyond what the law allows), and third-party material (QMutPy, astmonkey, MQT Bench circuits, Bugs4Q programs, QASMBench names, a Qiskit Textbook function) keeps its own licence.

### Where to read what

**Part A (nine circuits, Sections 4.2.1 to 4.2.3)**

| what | where |
|---|---|
| the circuits as Qiskit functions | `circuits/circuits.py` (Bell, GHZ, Deutsch-Jozsa, Grover, QFT, Parameterized, Shor, VQC, QRNG; `circuits/shor_helpers.py` for Shor) |
| each circuit as a gate list with its qubit count | `bench/spec.py` |
| each circuit as the code the tools mutate | `bench/circuits_src/<circuit>.py` (qmtx and QMutPy) and `bench/muskit_src/<circuit>.py` (flattened for Muskit) |
| the oracles: what "strong" and "weak" check | `bench/common.py` (`check` for behavioural tests, `check_operator` for operator tests, `_weak` for the weak oracle) |
| the tests given to qmtx | `bench/qtest_tests/test_<circuit>_<strong or weak>.py` and `test_<circuit>_operator_<strong or weak>.py` |
| the same tests for QMutPy | `bench/qmutpy_tests/` |
| the structural tests | `results/rerun_2026-11/partA_structural/pkg/as_tests/` (qmtx, Muskit) and `as_qmutpy_tests/` (QMutPy) |
| how all of the above were written from `bench/spec.py` | `bench/emit.py` (the three tools get the same test logic) |
| how Muskit is run on a circuit | `bench/run_muskit_bench.py` |
| how each tool's output becomes counts | `bench/parse_results.py` and `parse()` in `lib/live.py` |
| the exact command of every tool and cell, and the comparison with the archived counts | `lib/live.py` (live re-run), `lib/timing.py` (timing re-run) |
| the raw outputs of the paper's runs | `results/rerun_2026-11/parta/` (behavioural), `parta_operator/`, `partA_structural/`, `parta_qmutpy_py37/` (QMutPy on Python 3.7), and for qmtx's operator results `results/rerun_2026-12_dropequiv/operator/` |
| the scripts that build Tables 5 to 14 from the raw outputs | `results/rerun_2026-11/chapter/x1_page/make_x1_page.py` (Section 4.2.1), `x2_page/make_x2_page.py` (4.2.2), `operator_structural/make_page.py`, `x3_page/make_x3_page.py` (4.2.3) |

**Part B (Sections 4.3.1 to 4.3.4)**

| what | where |
|---|---|
| MQT Bench circuits (frozen OpenQASM) | `benchmarks/circuits/mqt/` |
| the tests for qmtx | `tests/benchmarks/test_mqt_<family>_<qubits>.py`; the expected states of the GOLDEN tests are in `tests/benchmarks/golden/` |
| the same circuits and tests for QMutPy | `benchmarks/tool_src/` and `tests/qmutpy/` |
| the six Bugs4Q pairs and their tests | `tests/benchmarks/_bugs4q.py` (buggy and fixed circuits) and `tests/benchmarks/test_bugs4q_b*.py` |
| a one-line description of every test | `tests/benchmarks/INDEX.md` |
| the raw outputs | `results/rerun_2026-11/partb/` and `results/rerun_2026-12_qmutpy37/`, with the Muskit scripts in `results/rerun_2026-12_ytime/scripts/` |
| the scripts that build Tables 16 to 20 | `results/rerun_2026-11/chapter/y1_page/`, `y2_page/`, `y3_page/`, `y4_page/` |

## 3. Requirements

- Windows 10 or 11, 64 bit. The harness uses Windows paths, `taskkill` and directory junctions.
- Python 3.9 or newer to run `setup_envs.py`, and `uv` (`pip install uv`).
- Internet access during `setup_envs.py` (PyPI packages, and the official NuGet package `python 3.7.9`, because uv does not provide Python 3.7 for Windows).
- Google Chrome at `C:\Program Files\Google\Chrome\Application\chrome.exe` (the page generators print their pages to PDF with it).
- About 1.5 GB of disk space with the environments, and a machine that is otherwise idle during the live stage.

## 4. Environments

`python setup_envs.py` creates, inside `envs/` and nowhere else:

| environment | interpreter | key packages (full lists in `environments/`) |
|---|---|---|
| `envs/qtest` | Python 3.13 | qiskit 2.6.0, qiskit-aer 0.18.0, numpy 2.5.4, pytest 9.1.1, qmtx (wheel in `qtest_wheel/`); matplotlib 3.10.9 and pymupdf 1.28.2 for the replay |
| `envs/muskit` | Python 3.10 | Muskit 0.0.3, qiskit-terra 0.22.4, qiskit 0.39.5, numpy 1.26.4 |
| `envs/qmutpy37` | Python 3.7.9 | QMutPy (MutPy fork in `vendor/`), qiskit-terra 0.24.2, numpy 1.21.6, pytest 7.4.4 |

The package lists were taken from the environments that produced the chapter. The rebuilt environments were compared with them package by package; apart from the two local packages (`astmonkey`, `mutpy`, installed from `vendor/`) and qmtx itself, the versions are identical.

## 5. Mapping: section of the paper to stage

The package was built from the experimental section as it stood before the paper was typeset. `inputs/full_chapter_X1_Y7.pdf` (17 pages) is that text, called "the chapter" in this README, and the replay compares against it. Its sections were numbered X.1 to X.6 (Part A), Y.1 to Y.7 (Part B) and "Setup", and the folders, generators and report of the package still use these labels. The paper numbers the same material as Section 4. The table gives both.

| section of the paper | label in the package | replay (all from archived raw outputs) | live re-run (fresh raw outputs) |
|---|---|---|---|
| 4.1 Setup (Table 4: tools, versions, environments) | Setup | yes | not re-run (twin counts come from qmtx's own output in the live runs, but are not compared separately) |
| 4.2.1 Mutants: quantity and quality (Tables 5 to 9, Fig. 2) | X.1 | yes | **yes**: qmtx, Muskit, QMutPy 3.7, for the behavioural, operator and structural tests (Muskit structural without Shor, as in the paper). The qmtx operator runs are compared with `results/rerun_2026-12_dropequiv/operator` |
| 4.2.2 Results per circuit (Tables 10 to 14, Figs. 3 to 6) and the findings below them | X.2 | yes | **yes** for the counts of the three tools' tables (same runs as 4.2.1); the side studies (insertion study, Shor registers, operator-by-gate) are replayed only |
| 4.2.3 Time (Table 15, Fig. 7) | X.3 | yes | **`reproduce.bat --timing`** (all three tools, both oracles, behavioural, operator and structural tests; the live stage also records one time per run in `output/live`, not compared) |
| 4.3.1 Mutants, MQT Bench 3 to 5 qubits (Table 16, Fig. 8) | Y.1 | yes | **yes**: qmtx, Muskit, QMutPy 3.7 (1 repetition) |
| 4.3.2 Time, MQT Bench (Table 17, Fig. 9) | Y.2 | yes | **`reproduce.bat --timing`** (41 circuits, three tools) |
| 4.3.3 Time as the circuit grows, QFT at 6, 8 and 12 qubits (Table 18, Fig. 10) | Y.3 | yes | counts: qmtx only in the live stage; times and counts of all three tools through **`reproduce.bat --timing`** (full scope only) |
| 4.3.4 Real faults, Bugs4Q (Tables 19 and 20, Fig. 11) | Y.4 | yes | qmtx only; Muskit, QMutPy, the "mutants identical to the real bug" check and the b43 coupling check **not re-run** |
| 4.4 Limitations and threats to validity | X.4, X.6, Y.6, Y.7 | yes (text) | not applicable; the sampling check quoted under the limits of Part B is **not re-run** |
| (no section of its own in Section 4) | X.5, Y.5 "not compared" | yes (text) | not applicable |

What no command of the package repeats: the side studies of Section 4.2.2, the crash pairing of QMutPy's kills, the Muskit and QMutPy runs of Section 4.3.4, and the sampling check of Section 4.4. They are reproduced from the archived raw files by the replay.

## 6. How to read the result

- **Replay**: "page N identical" means the text of page N of the rebuilt PDF equals the published page, character for character after whitespace normalisation. This shows that the published numbers follow from the archived raw outputs through the generator scripts. **It does not re-measure anything.**
- **Live, MATCH** means the deterministic counts equal the archived ones: qmtx generated, filtered, executed, killed; Muskit and QMutPy generated and invalid (Muskit errored, QMutPy incompetent).
- Kill counts of **Muskit** (random rotation angles) and **QMutPy** (the inserted gate is the first item of a Python set; its order changes between runs) are random. The report prints the fresh value next to the archived value(s) and does not judge them. For QMutPy the chapter's kill counts also remove the crashing mutants, which needs a second re-run (`results/rerun_2026-11/chapter/x1_page/scripts/rerun_qmutpy_kills.py`) that this package does not repeat; the live stage compares MutPy's raw "killed" count with the archived raw count instead.
- **Times** are hardware-bound, and the compiled qmtx runs about twice as fast as the interpreted source that the chapter's qmtx times were measured with, so the fresh qmtx times will not equal the archived ones. The chapter's times are medians of 6 runs (Section 4.2.3) or 3 runs (Section 4.3.2) on one laptop (i7-1185G7, AC power, high-performance plan). `reproduce.bat --timing` repeats the measurement on the reader's machine and prints the fresh and the archived medians side by side. It **judges only** that every real run reproduces the mutant counts, that every zero-mutant run reports 0 mutants, and that in Part B qmtx is faster than Muskit and than QMutPy on each circuit (total time and time per generated mutant). It does not judge the times themselves, and it does not repeat the two-session design of Section 4.2.3: it takes the median of its own repetitions in one session. Keep the laptop on AC power and close other programs while it runs.
- **Zero-mutant runs** (the fixed cost F): qmtx with `-p x3_null_qtest` (`generate_all_mutants` returns an empty list), Muskit through `muskit_null_run.py` (`createMutants` does nothing), QMutPy with the operator `EXS` only (no mutant in these circuits). T - F is all the mutant work.

## 7. qmtx build and data availability

All qmtx results of the live and replay stages can be produced with one qmtx build, shipped as a compiled wheel in `qtest_wheel/` (native extension modules for Windows 64 bit and Python 3.13; see `qtest_wheel/README.md`). The source code of qmtx is not part of this package. The report prints the wheel's file name and the start of its SHA-256, and the qmtx version the environment imports, so that a reader can see which build produced a run. The replay needs qmtx only in one page generator (`x2_page`), which imports `qtest.mutants.generate_all_mutants` and `qtest.mutant_filter.filter_mutants`; the facts about qmtx's source code that other generators check (for example the statevector qubit limit) are recorded in `results/rerun_2026-11/chapter/qtest_source_facts.json` for the commit that produced the results.

The archived raw outputs in `results/`, the tests and the circuits are plain text (Python, QASM, JSON, CSV, logs), so the package can be deposited in a public repository and cited in the Data availability statement. Third-party tools keep their own licences (Muskit, MutPy/QMutPy, Qiskit, MQT Bench, Bugs4Q).

## 8. Results of the run on this machine

Full run of `reproduce.bat` on 19 December 2026 on the original laptop, in this folder with environments built by `setup_envs.py` (the live stage took 3359 s, the replay about 35 s). The run read 353,336 files; none lies outside this folder except the Python installations. Chapter PDF `c188d42e...` (17 pages). This full run used a qmtx wheel built from the qmtx commit without compiling it. Raw report: `output/REPORT.md`.

**Replay: 17 of 17 pages identical** to the published PDF; none of the 13 generator steps failed.

**Live: 258 runs, 258 MATCH, 0 DIFFERS, 0 failed.**

| part | tool | runs | deterministic counts equal to archived |
|---|---|---|---|
| 4.2.1/4.2.2 behavioural (9 circuits x strong/weak) | qmtx | 18 | 18 (generated, filtered, executed, killed) |
| | Muskit | 18 | 18 (generated, errored) |
| | QMutPy 3.7 | 18 | 18 (generated, incompetent) |
| 4.2.1/4.2.2 operator | qmtx | 18 | 18 (compared with `results/rerun_2026-12_dropequiv/operator`) |
| | QMutPy 3.7 | 18 | 18 |
| 4.2.1/4.2.2 structural (exact, loose) | qmtx, QMutPy 3.7 | 18 + 18 | 36 |
| 4.3.1 MQT Bench, 41 circuits | qmtx, Muskit, QMutPy 3.7 | 41 each | 123 |
| 4.3.3 QFT 6, 8, 12 qubits | qmtx | 3 | 3 |
| 4.3.4 Bugs4Q, 6 pairs | qmtx | 6 | 6 |

The qmtx totals of the behavioural table (Table 5), recomputed from the 18 fresh runs, equal the chapter: generated 2044, filtered 435, executed 1609, killed 1609 (strong) and 440 (weak). Each of these numbers is also checked to occur in the published PDF, the killed totals in their own table row.

Where the fresh run is **not** identical, and it is expected:

- **Muskit kill counts** (random rotation angles): in 42 of 59 cells with a saved reference the fresh count lies outside the min to max of the archived runs, which are only 1 to 3 runs (the paper says Muskit varies between runs, Sections 4.1 and 4.4). Among the 55 cells with at least 20 archived kills the median relative gap to the first archived run is 1.5% and the largest 16.4%. Muskit's generated counts are identical in all 59 cells, and its errored counts in the 18 Part A cells.
- **QMutPy raw "killed" counts** (random inserted gate): 92 of 95 cells fall inside the archived range or equal the single archived value. The three outside are Shor behavioural strong (30 fresh, 44 archived), Shor behavioural weak (16 against 18) and Shor operator weak (44 against 32). These are MutPy's raw kill counts; the chapter reports kills after removing crashes and after pairing the weak verdict with the strong run's mutants (Section 4.2.1), a step this package does not repeat. QMutPy's *killed* and *score* columns of X.1 to X.2c are therefore reproduced only by the replay, not by a fresh run. What the fresh run does confirm for QMutPy is the mutant pool: generated and incompetent counts equal in all 95 cells.
- **Deutsch-Jozsa, weak oracle: refreshed references.** The four single-tool reference logs of this cell (`results/rerun_2026-11/partA/muskit/dj_weak.txt`, `.rep2`, `.rep3` and `results/rerun_2026-11/partA_qmutpy_py37/dj_weak.txt`) had been made before the fix of the DJ weak test and were regenerated afterwards with the live stage's commands and environments (Muskit 0.0.3, MutPy 0.6.1): Muskit kills 25, 25 and 29 of 267, QMutPy raw kills 30 of 165; generated, errored and incompetent counts are unchanged. The figures above are counted against these logs, using the fresh values of the full run. The replay does not read the Muskit logs and reads only the generated, incompetent and timeout counts of the QMutPy log.
- **Times**: recorded for every live run (`output/live/live_results.jsonl`), not compared.

**Compiled qmtx build.** The compiled wheel in `qtest_wheel/` was checked after that run, without repeating the Muskit and QMutPy runs: the replay (17 of 17 pages identical), and all 104 qmtx cells of the live stage (54 of Part A, 41 of Section 4.3.1, 3 of Section 4.3.3, 6 of Section 4.3.4), whose generated, filtered, executed and killed counts equal the archived ones in every cell (104 of 104 MATCH, about 10 minutes).

**Added after that full run** (the full run above covered 258 runs; the live stage now has 292):
- The 34 Muskit runs of the operator tests (9 circuits x strong/weak, including Shor) and of the structural tests (8 circuits x exact/loose, not Shor) were run in full once, separately: 34 of 34 MATCH. Generated and errored counts equal the archived ones in every cell. The operator runs use the generation seed 0 of the archived runs, so their kill counts were equal too in all 18 cells; the structural kill counts equal the archived ones in all 16 cells. Kill counts are still not judged.
- `reproduce.bat --quick` (replay plus live re-run of Bell, now 18 runs): 17 of 17 pages identical, 18 of 18 MATCH.
- `reproduce.bat --timing --quick` (Bell, 3 small MQT Bench circuits, 1 repetition, 54 timed processes, about 2.5 min): every real run reproduced its counts, every zero-mutant run reported 0 mutants, and qmtx was faster than Muskit and than QMutPy on the 3 circuits. The Part B cells of the 6, 8 and 12 qubit QFT (all three tools) were each run once through the timing code to check the commands and counts.
- The full `reproduce.bat --timing` (3 repetitions, every cell) has **not** been run to completion; its duration is an estimate from the archived timing runs. The same holds for its Part B part.

What this does **not** show: nothing here re-measured the Muskit and QMutPy results of Section 4.3.4 or the side studies; those numbers are reproduced only to the extent that the archived raw files produce them (replay). The times of Sections 4.2.3 and 4.3.2 can be measured again with `--timing`, but are expected to differ from the archived ones.

## 9. Known limitations and things that are not reproduced

- The replay uses archived raw outputs; only the live stage and the timing mode re-measure, and only where section 5 says so.
- No random seeds were fixed for Muskit and QMutPy in the original runs, so their kill counts can never be reproduced exactly; the paper says so (Sections 4.1 and 4.4).
- Chrome's PDF text layout is deterministic on the original machine; on another machine fonts could change the page text without changing any number.
- The package was tested only at the path where it was built and on the original laptop. Rebuilding the environments with `setup_envs.py` was tested on the same machine.
- A few archived Muskit scripts (`results/rerun_2026-12_ytime/scripts/b1_muskit_*.py`) contain an absolute path of the original machine; the live stage rewrites it in copies under `work/live_scripts/`.
- The archived raw outputs that the chapter is built from were produced between 19 November and 18 December 2026; their dates are in the `results/` folder names.
