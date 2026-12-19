# Rerun 2026-11, part A: 9 standard circuits (branch main)

Written for: the project owner, as a record of the rerun after the qtest optimizations. All numbers come from files in `results/rerun_2026-11/partA/`.

## Comparability rule

Scores may be compared across tools only where the same developer test judges the mutants (qtest, Muskit with our judging loop, QMutPy). Even then raw and effective scores are not strictly comparable, because the tools use different mutant pools and different denominators (qtest filters equivalent and duplicate mutants first; Muskit and QMutPy do not). QCRMut uses its own chi-square oracle and is never compared with the others. Times are whole-process wall clock and include start-up.

## Setup and deviations from the plan

- Environment data: `results/rerun_2026-11/env_versions.txt` [RAN]. qtest_src was at `bd1b6b85e6ad6ae5cc994d7ef30eb4edf4281d64` (the same hash as qtest `main`, version 2.0.0). The hash is recorded; no tag or branch was created.
- Power: AC, power plan High performance (a copy of the Windows high performance scheme was created and activated before the run).
- The working tree was not clean at the start: `qtest_src` shows as modified (its worktree was moved from `b5ee4b1` to `bd1b6b8` on request) and `planner/` is untracked. Both are listed in env_versions.txt.
- `./reproduce.sh run` was not called directly, because it deletes the existing `results/<tool>` folders. The same `bench/run_tool.py` commands (full variant, small set) were run through `results/rerun_2026-11/run_partA.sh` with `BENCH_RESULTS_DIR` pointing to the new folder. The sampled and estimate qtest variants were NOT RUN (outside the requested scope).
- 3 runs back to back per tool, circuit and test; the median whole-process wall clock is reported. QCRMut was also run 3 times per circuit by the driver; its time is the median of 3.
- QCRMut was run on all 9 circuits, both as released and with the one-line patch (the old report ran the patched version only on the four crashing circuits).
- Counts identical across the 3 repetitions: qtest yes, QMutPy yes, QCRMut yes, Muskit NO (see the Muskit spread table).

## Strong test [RAN]

Sources: `partA/qtest/<circuit>_strong.txt`, `partA/muskit/<circuit>_strong.txt`, `partA/qmutpy/<circuit>_strong.txt`, `partA/*/runs.jsonl`. Scores in percent. Columns 3 to 7 are qtest, 8 to 12 Muskit, 13 to 17 QMutPy. raw = killed / generated; eff = killed / executed.

| circuit | qubits | gen | filt | exec | raw | eff | gen | err | exec | raw | eff | gen | inc | exec | raw | eff |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Bell | 2 | 70 | 12 | 58 | 82.9% | 100.0% | 93 | 8 | 85 | 57.0% | 62.4% | 48 | 26 | 22 | 45.8% | 100.0% |
| QRNG | 3 | 87 | 21 | 66 | 75.9% | 100.0% | 150 | 0 | 150 | 57.3% | 57.3% | 63 | 33 | 30 | 47.6% | 100.0% |
| GHZ | 3 | 135 | 24 | 111 | 82.2% | 100.0% | 136 | 0 | 136 | 67.6% | 67.6% | 75 | 41 | 34 | 45.3% | 100.0% |
| Deutsch-Jozsa | 3 | 215 | 53 | 162 | 75.3% | 100.0% | 267 | 0 | 267 | 63.7% | 63.7% | 153 | 81 | 72 | 46.4% | 98.6% |
| Grover | 2 | 296 | 46 | 250 | 84.5% | 100.0% | 396 | 28 | 368 | 68.7% | 73.9% | 264 | 140 | 124 | 44.7% | 95.2% |
| QFT | 3 | 286 | 124 | 162 | 56.6% | 100.0% | 174 | 0 | 174 | 55.7% | 55.7% | 159 | 84 | 75 | 32.7% | 69.3% |
| Parameterized | 1 | 30 | 6 | 24 | 80.0% | 100.0% | 81 | 21 | 60 | 54.3% | 73.3% | 48 | 26 | 22 | 43.8% | 95.5% |
| VQC | 4 | 435 | 42 | 393 | 90.3% | 100.0% | 396 | 0 | 396 | 80.8% | 80.8% | 297 | 165 | 132 | 43.1% | 97.0% |
| Shor (mod 15) | 8 | 490 | 107 | 383 | 78.2% | 100.0% | 307 | 0 | 307 | 67.1% | 67.1% | 50 | 26 | 24 | 46.0% | 95.8% |

## Weak test [RAN]

Sources: `partA/qtest/<circuit>_weak.txt`, `partA/muskit/<circuit>_weak.txt`, `partA/qmutpy/<circuit>_weak.txt`, `partA/*/runs.jsonl`. Scores in percent. Columns 3 to 7 are qtest, 8 to 12 Muskit, 13 to 17 QMutPy. raw = killed / generated; eff = killed / executed.

| circuit | qubits | gen | filt | exec | raw | eff | gen | err | exec | raw | eff | gen | inc | exec | raw | eff |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Bell | 2 | 70 | 12 | 58 | 65.7% | 79.3% | 93 | 8 | 85 | 43.0% | 47.1% | 48 | 26 | 22 | 41.7% | 90.9% |
| QRNG | 3 | 87 | 21 | 66 | 0.0% | 0.0% | 150 | 0 | 150 | 0.0% | 0.0% | 63 | 33 | 30 | 0.0% | 0.0% |
| GHZ | 3 | 135 | 24 | 111 | 66.7% | 81.1% | 136 | 0 | 136 | 48.5% | 48.5% | 75 | 41 | 34 | 41.3% | 91.2% |
| Deutsch-Jozsa | 3 | 215 | 53 | 162 | 0.0% | 0.0% | 267 | 0 | 267 | 0.0% | 0.0% | 153 | 81 | 72 | 0.0% | 0.0% |
| Grover | 2 | 296 | 46 | 250 | 53.4% | 63.2% | 396 | 28 | 368 | 32.1% | 34.5% | 264 | 140 | 124 | 21.2% | 45.2% |
| QFT | 3 | 286 | 124 | 162 | 0.0% | 0.0% | 174 | 0 | 174 | 0.0% | 0.0% | 159 | 84 | 75 | 3.8% | 8.0% |
| Parameterized | 1 | 30 | 6 | 24 | 10.0% | 12.5% | 81 | 21 | 60 | 7.4% | 10.0% | 48 | 26 | 22 | 22.9% | 50.0% |
| VQC | 4 | 435 | 42 | 393 | 0.0% | 0.0% | 396 | 0 | 396 | 0.0% | 0.0% | 297 | 165 | 132 | 21.5% | 48.5% |
| Shor (mod 15) | 8 | 490 | 107 | 383 | 19.6% | 25.1% | 307 | 0 | 307 | 17.9% | 17.9% | 50 | 26 | 24 | 28.0% | 58.3% |

## Muskit repetition spread [RAN]

Muskit's counts are not identical across the 3 repetitions (the main tables above show repetition 1 only; no seed was set or changed). Values are killed/executed (generated) for repetitions 1, 2, 3. Source: `partA/muskit/<circuit>_<test>.txt`, `.rep2.txt`, `.rep3.txt`.

| circuit | weak | strong |
|---|---|---|
| Bell | 40/85 (93); 37/85 (93); 38/85 (93) | 53/85 (93); 54/85 (93); 59/85 (93) |
| QRNG | 0/150 (150); 0/150 (150); 0/150 (150) | 86/150 (150); 84/150 (150); 87/150 (150) |
| GHZ | 66/136 (136); 68/136 (136); 66/136 (136) | 92/136 (136); 87/136 (136); 91/136 (136) |
| Deutsch-Jozsa | 0/267 (267); 0/267 (267); 0/267 (267) | 170/267 (267); 169/267 (267); 178/267 (267) |
| Grover | 127/368 (396); 126/368 (396); 124/368 (396) | 272/368 (396); 265/368 (396); 272/368 (396) |
| QFT | 0/174 (174); 0/174 (174); 0/174 (174) | 97/174 (174); 94/174 (174); 93/174 (174) |
| Parameterized | 6/60 (81); 4/60 (81); 3/60 (81) | 44/60 (81); 43/60 (81); 44/60 (81) |
| VQC | 0/396 (396); 0/396 (396); 0/396 (396) | 320/396 (396); 311/396 (396); 321/396 (396) |
| Shor (mod 15) | 55/307 (307); 49/307 (307); 54/307 (307) | 206/307 (307); 205/307 (307); 210/307 (307) |

## Median whole-process wall clock in seconds (3 runs) [RAN]

Source: `partA/<tool>/runs.jsonl`, field `seconds`.

| circuit | qtest weak / strong | Muskit weak / strong | QMutPy weak / strong |
|---|---|---|---|
| Bell | 1.1 / 1.1 | 2.1 / 1.9 | 1.8 / 1.6 |
| QRNG | 1.1 / 1.1 | 2.4 / 2.2 | 1.8 / 2.1 |
| GHZ | 1.1 / 1.1 | 2.3 / 2.2 | 1.8 / 1.7 |
| Deutsch-Jozsa | 1.4 / 1.4 | 3.2 / 3.1 | 2.5 / 2.7 |
| Grover | 1.5 / 1.4 | 4.0 / 3.8 | 3.9 / 3.9 |
| QFT | 1.4 / 1.4 | 2.6 / 2.5 | 2.7 / 2.7 |
| Parameterized | 1.2 / 1.1 | 1.9 / 1.9 | 1.5 / 1.5 |
| VQC | 1.6 / 1.8 | 3.7 / 3.9 | 4.1 / 4.1 |
| Shor (mod 15) | 5.3 / 5.1 | 23.0 / 27.2 | 5.9 / 6.0 |

## QCRMut (own chi-square oracle, 256 mutants, seed 42) [RAN]

Own oracle, not comparable to the tables above. Sources: `partA/qcrmut/<circuit>_own.txt` and `partA/qcrmut_patched/<circuit>_own.txt` (plus `.rep2`, `.rep3`), `runs.jsonl`. Time is the median of 3 runs.

| circuit | qubits | as released | with one-line patch |
|---|---|---|---|
| Bell | 2 | score 82.81% (212 killed of 256), 41.6 s | score 82.81% (212 killed of 256), 47.9 s |
| QRNG | 3 | CRASH (3 of 3 runs): IndexError: tuple index out of range | score 58.98% (151 killed of 256), 47.5 s |
| GHZ | 3 | CRASH (3 of 3 runs): IndexError: tuple index out of range | score 76.56% (196 killed of 256), 46.1 s |
| Deutsch-Jozsa | 3 | CRASH (3 of 3 runs): IndexError: tuple index out of range | score 81.25% (208 killed of 256), 47.2 s |
| Grover | 2 | score 88.67% (227 killed of 256), 41.7 s | score 88.67% (227 killed of 256), 44.5 s |
| QFT | 3 | CRASH (3 of 3 runs): IndexError: tuple index out of range | score 56.64% (145 killed of 256), 47.7 s |
| Parameterized | 1 | score 87.11% (223 killed of 256), 45.1 s | score 87.11% (223 killed of 256), 47.6 s |
| VQC | 4 | score 75.00% (192 killed of 256), 51.5 s | score 75.00% (192 killed of 256), 53.2 s |
| Shor (mod 15) | 8 | score 72.27% (185 killed of 256), 50.5 s | score 72.27% (185 killed of 256), 59.0 s |

## qtest: old versus new [RAN new; old from file]

New values: `partA/qtest/`. Old values: `findings_and_todo3.md` section 4 (generated, filtered, executed, scores, time) and `results/qtest.csv` (killed; the findings file prints scores, not killed counts). The old run used qtest commit `b5ee4b1`. Time is the median of 3 whole-process runs. Changed cells are marked with `*`.

| circuit | test | generated old / new | filtered old / new | executed old / new | killed old / new | raw old / new | eff old / new | time s old / new |
|---|---|---|---|---|---|---|---|---|
| Bell | weak | 70 / 70 | 12 / 12 | 58 / 58 | 46 / 46 | 65.7% / 65.7% | 79.3% / 79.3% | 1.2 / 1.1 |
| Bell | strong | 70 / 70 | 12 / 12 | 58 / 58 | 58 / 58 | 82.9% / 82.9% | 100.0% / 100.0% | 1.1 / 1.1 |
| QRNG | weak | 87 / 87 | 21 / 21 | 66 / 66 | 0 / 0 | 0.0% / 0.0% | 0.0% / 0.0% | 1.3 / 1.1 |
| QRNG | strong | 87 / 87 | 21 / 21 | 66 / 66 | 66 / 66 | 75.9% / 75.9% | 100.0% / 100.0% | 1.4 / 1.1 |
| GHZ | weak | 135 / 135 | 24 / 24 | 111 / 111 | 90 / 90 | 66.7% / 66.7% | 81.1% / 81.1% | 1.4 / 1.1 |
| GHZ | strong | 135 / 135 | 24 / 24 | 111 / 111 | 111 / 111 | 82.2% / 82.2% | 100.0% / 100.0% | 1.4 / 1.1 |
| Deutsch-Jozsa | weak | 215 / 215 | 53 / 53 | 162 / 162 | 0 / 0 | 0.0% / 0.0% | 0.0% / 0.0% | 1.5 / 1.4 |
| Deutsch-Jozsa | strong | 215 / 215 | 53 / 53 | 162 / 162 | 162 / 162 | 75.3% / 75.3% | 100.0% / 100.0% | 1.5 / 1.4 |
| Grover | weak | 296 / 296 | 46 / 46 | 250 / 250 | 158 / 158 | 53.4% / 53.4% | 63.2% / 63.2% | 1.6 / 1.5 |
| Grover | strong | 296 / 296 | 46 / 46 | 250 / 250 | 250 / 250 | 84.5% / 84.5% | 100.0% / 100.0% | 1.6 / 1.4 |
| QFT | weak | 286 / 286 | 124 / 124 | 162 / 162 | 0 / 0 | 0.0% / 0.0% | 0.0% / 0.0% | 1.7 / 1.4 |
| QFT | strong | 286 / 286 | 124 / 124 | 162 / 162 | 162 / 162 | 56.6% / 56.6% | 100.0% / 100.0% | 1.7 / 1.4 |
| Parameterized | weak | 30 / 30 | 6 / 6 | 24 / 24 | 3 / 3 | 10.0% / 10.0% | 12.5% / 12.5% | 1.3 / 1.2 |
| Parameterized | strong | 30 / 30 | 6 / 6 | 24 / 24 | 24 / 24 | 80.0% / 80.0% | 100.0% / 100.0% | 1.3 / 1.1 |
| VQC | weak | 435 / 435 | 42 / 42 | 393 / 393 | 0 / 0 | 0.0% / 0.0% | 0.0% / 0.0% | 2.1 / 1.6 |
| VQC | strong | 435 / 435 | 42 / 42 | 393 / 393 | 393 / 393 | 90.3% / 90.3% | 100.0% / 100.0% | 1.8 / 1.8 |
| Shor (mod 15) | weak | 490 / 490 | 107 / 107 | 383 / 383 | 96 / 96 | 19.6% / 19.6% | 25.1% / 25.1% | 8.2 / 5.3 |
| Shor (mod 15) | strong | 490 / 490 | 107 / 107 | 383 / 383 | 383 / 383 | 78.2% / 78.2% | 100.0% / 100.0% | 9.0 / 5.1 |

Rows where a qtest raw or effective score differs from the old value: none.

