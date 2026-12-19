# Benchmark results: qtest on MQT Bench, QASMBench and Bugs4Q; Muskit and QMutPy comparison; QuMuS review

Branch `benchmarks-literature`. qtest (qmtx): an earlier build than the compiled one in `qtest_wheel/`, run without modification. Qiskit 2.6.2, Python 3.12, 4 cores / 15 GB RAM Linux container, one run per circuit. All numbers below are measured; raw outputs are in `results/raw/`.
Runtime = wall clock of the whole `pytest` process (includes ~1 to 2 s of import time). `estimate` = qtest's own `--estimate` prediction; for the 65 runs longer than 5 s, estimate/actual ranged 0.87 to 1.18 (median 0.98).

**READ FIRST: the tests.** Benchmarks provide circuits, not tests. Every circuit has its own test file in `tests/benchmarks/` (index: `tests/benchmarks/INDEX.md`), first line = property checked and why. Types:
- *analytic / deterministic*: property derived from the algorithm (GHZ, W state, graph state, QFT, Grover success probability, QPE bounds, BV/DJ outputs, QRNG uniformity) or "single basis state with probability 1" where the bitstring was **recorded from the unmutated circuit** (QASMBench ships no expected outputs).
- *GOLDEN*: output state must equal the state of the unmutated circuit (fidelity > 1-1e-9). This is a self-regression test, **not an independent specification**; it is strong (full state) so scores on GOLDEN rows mostly measure how many mutants change the state, not whether the algorithm is right.
Scores are only as meaningful as these tests; please review them before trusting any score. Known weak spots I noticed: `dj_*` checks only the data register (ancilla unconstrained, so many survivors are "weak_assertion_fully_blind"); tests built from |0..0> cannot see mutants on gates that act trivially on |0>, which qtest filters as `input_masked`.
Circuit preparation: MQT circuits (ALG level, MQT default seeds, measurements removed) and QASMBench circuits (final measurements removed) were transpiled with `optimization_level=0` to qtest's 25-gate registry so composite blocks are mutable; barriers removed in 5 QASMBench circuits (`benchmarks/barriers_removed.json`) because of a qtest bug.

## Summary

| benchmark | circuits run (ok) | skipped | failed | not run (reason) | qtest mean raw score | qtest mean effective score | circuits with survivors | total mutants run |
|---|---|---|---|---|---|---|---|---|
| MQT Bench (14 families x sizes 3,4,5,6,7,8,10,12 qubits = 112) | 107 | 1 | 4 | 0 | 74.8% | 93.6% | 19 | 519220 |
| QASMBench small+medium (69 directories) | 37 | 3 | 2 | 25 (see below) | 76.8% | 95.4% | 6 | 246066 |
| Bugs4Q (43 Qiskit pairs + 9 Cirq/Q#) | 6 pairs tested | 0 | 2 excluded after port (no valid spec) | 35 Qiskit pairs incompatible + 9 non-Qiskit | see Bugs4Q table | | | |

Mean scores are unweighted means over circuits that completed; they mix test types (GOLDEN vs analytic), so compare within rows of the same type only.
Failed MQT/QASMBench circuits: {'skipped: estimate 32 min': 2, 'failed: OOM during --estimate (killed rc -9)': 6, 'skipped: estimate 44 min': 1, 'skipped: estimate phase (mutant generation+filtering+timing) alone exceeded 30 min': 1}.
QASMBench not run: {'incompatible with qtest (unitary-only): mid-circuit measurement': 2, 'failed: qasm2 load error': 5, 'incompatible with qtest (unitary-only): if_else': 3, 'incompatible with qtest (unitary-only): if_else, reset': 2, 'incompatible with qtest (unitary-only): reset': 2, 'failed: no test written': 4, 'skipped: 660573 gates in the raw circuit': 1, 'out of scope: no .qasm file in benchmark directory': 1, 'out of scope: 26 qubits > 24 simulation limit': 1, 'out of scope: 25 qubits > 24 simulation limit': 2, 'skipped: 2306096 gates in the raw circuit': 1, 'out of scope: 27 qubits > 24 simulation limit': 1}.

Headline observations (measured):
- Measured split: of 144 completed MQT/QASMBench circuits, 93 use analytic/deterministic tests (24 have survivors) and 51 use GOLDEN tests (1 has survivors: QASMBench quantumwalks_n2, 7 survivors). Survivors by family: `dj` (all 8 sizes, test checks data register only), `qpeinexact` (all 8 sizes; test is a probability bound, so phase/ancilla changes survive), `grover` 4-6 (phase-blind), QASMBench `bv_n14`, `qrng_n4`; and `undetermined` survivors on circuits wider than the simulation limit (`bigadder_n18`, `bv_n19`, `cat_state_n22`). Every other completed circuit has effective score 100%.
- Bugs4Q: on all 6 ported pairs the benchmark test passes on the fixed version and fails on the buggy version, but a single qtest mutant reproduces the buggy circuit operator in only 2 of 6 pairs (b23 via `qubit_swap`, b24 via `replacement`); see table.
- Muskit and QMutPy results: see tool comparison section (same test function judges every tool's mutants).

## MQT Bench

| circuit | qubits | depth | mutants generated | killed | survived | raw score | effective score | runtime (s) | estimate (s) | filtered | survivor diagnosis | test type |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ae_3 | 3 | 40 | 2318 | 2069 | 0 | 89.3% | 100.0% | 8.9 | 8.2 | 249 | - | GOLDEN |
| bv_3 | 3 | 3 | 189 | 129 | 0 | 68.3% | 100.0% | 0.8 | 0.1 | 60 | - | analytic/deterministic |
| dj_3 | 3 | 6 | 387 | 178 | 113 | 46.0% | 61.2% | 0.9 | 0.4 | 96 | weak_assertion_fully_blind: 99, weak_assertion_phase_blind: 14 | analytic/deterministic |
| ghz_3 | 3 | 3 | 135 | 111 | 0 | 82.2% | 100.0% | 0.7 | 0.1 | 24 | - | analytic/deterministic |
| graphstate_3 | 3 | 4 | 249 | 205 | 0 | 82.3% | 100.0% | 0.9 | 0.2 | 44 | - | analytic/deterministic |
| grover_3 | 3 | 16 | 814 | 671 | 0 | 82.4% | 100.0% | 1.9 | 1.3 | 143 | - | analytic/deterministic |
| qaoa_3 | 3 | 7 | 393 | 354 | 0 | 90.1% | 100.0% | 1.6 | 1.0 | 39 | - | GOLDEN |
| qft_3 | 3 | 6 | 286 | 175 | 0 | 61.2% | 100.0% | 0.9 | 0.3 | 111 | - | analytic/deterministic |
| qftentangled_3 | 3 | 8 | 414 | 373 | 0 | 90.1% | 100.0% | 1.3 | 0.6 | 41 | - | analytic/deterministic |
| qnn_3 | 3 | 8 | 575 | 496 | 0 | 86.3% | 100.0% | 1.5 | 0.9 | 79 | - | GOLDEN |
| qpeexact_3 | 3 | 6 | 292 | 192 | 0 | 65.8% | 100.0% | 0.9 | 0.3 | 100 | - | analytic/deterministic |
| qpeinexact_3 | 3 | 7 | 350 | 86 | 183 | 24.6% | 32.0% | 1.1 | 0.5 | 81 | weak_assertion_fully_blind: 108, weak_assertion_phase_blind: 75 | analytic/deterministic |
| vqe_real_amp_3 | 3 | 10 | 583 | 557 | 0 | 95.5% | 100.0% | 1.4 | 1.0 | 26 | - | GOLDEN |
| wstate_3 | 3 | 6 | 363 | 306 | 0 | 84.3% | 100.0% | 1.0 | 0.3 | 57 | - | analytic/deterministic |
| ae_4 | 4 | 59 | 4663 | 4152 | 0 | 89.0% | 100.0% | 22.4 | 22.2 | 511 | - | GOLDEN |
| bv_4 | 4 | 3 | 286 | 192 | 0 | 67.1% | 100.0% | 0.8 | 0.3 | 94 | - | analytic/deterministic |
| dj_4 | 4 | 6 | 599 | 262 | 181 | 43.7% | 59.1% | 1.3 | 0.6 | 156 | weak_assertion_fully_blind: 169, weak_assertion_phase_blind: 12 | analytic/deterministic |
| ghz_4 | 4 | 4 | 214 | 174 | 0 | 81.3% | 100.0% | 0.8 | 0.2 | 40 | - | analytic/deterministic |
| graphstate_4 | 4 | 4 | 388 | 315 | 0 | 81.2% | 100.0% | 1.1 | 0.4 | 73 | - | analytic/deterministic |
| grover_4 | 4 | 79 | 5943 | 5467 | 91 | 92.0% | 98.4% | 29.3 | 29.1 | 385 | weak_assertion_phase_blind: 91 | analytic/deterministic |
| qaoa_4 | 4 | 7 | 556 | 479 | 0 | 86.2% | 100.0% | 2.1 | 1.3 | 77 | - | GOLDEN |
| qft_4 | 4 | 8 | 654 | 381 | 0 | 58.3% | 100.0% | 1.5 | 0.9 | 273 | - | analytic/deterministic |
| qftentangled_4 | 4 | 10 | 882 | 801 | 0 | 90.8% | 100.0% | 2.1 | 1.6 | 81 | - | analytic/deterministic |
| qnn_4 | 4 | 9 | 971 | 826 | 0 | 85.1% | 100.0% | 2.2 | 1.7 | 145 | - | GOLDEN |
| qpeexact_4 | 4 | 8 | 545 | 337 | 0 | 61.8% | 100.0% | 1.2 | 0.6 | 208 | - | analytic/deterministic |
| qpeinexact_4 | 4 | 10 | 699 | 299 | 255 | 42.8% | 54.0% | 1.6 | 1.4 | 145 | weak_assertion_fully_blind: 136, weak_assertion_phase_blind: 119 | analytic/deterministic |
| vqe_real_amp_4 | 4 | 11 | 997 | 953 | 0 | 95.6% | 100.0% | 2.5 | 1.8 | 44 | - | GOLDEN |
| wstate_4 | 4 | 8 | 643 | 549 | 0 | 85.4% | 100.0% | 1.3 | 0.7 | 94 | - | analytic/deterministic |
| ae_5 | 5 | 78 | 8592 | 7669 | 0 | 89.3% | 100.0% | 51.0 | 50.5 | 923 | - | GOLDEN |
| bv_5 | 5 | 4 | 479 | 310 | 0 | 64.7% | 100.0% | 1.1 | 0.4 | 169 | - | analytic/deterministic |
| dj_5 | 5 | 7 | 853 | 356 | 267 | 41.7% | 57.1% | 1.7 | 1.2 | 230 | weak_assertion_fully_blind: 253, weak_assertion_phase_blind: 14 | analytic/deterministic |
| ghz_5 | 5 | 5 | 307 | 247 | 0 | 80.5% | 100.0% | 0.8 | 0.2 | 60 | - | analytic/deterministic |
| graphstate_5 | 5 | 5 | 555 | 445 | 0 | 80.2% | 100.0% | 1.3 | 0.6 | 110 | - | analytic/deterministic |
| grover_5 | 5 | 321 | 28533 | 27644 | 185 | 96.9% | 99.3% | 464.0 | 456.8 | 704 | weak_assertion_phase_blind: 185 | analytic/deterministic |
| qaoa_5 | 5 | 10 | 1333 | 1206 | 0 | 90.5% | 100.0% | 7.1 | 6.2 | 127 | - | GOLDEN |
| qft_5 | 5 | 10 | 1145 | 645 | 0 | 56.3% | 100.0% | 2.6 | 1.9 | 500 | - | analytic/deterministic |
| qftentangled_5 | 5 | 12 | 1499 | 1368 | 0 | 91.3% | 100.0% | 3.9 | 3.5 | 131 | - | analytic/deterministic |
| qnn_5 | 5 | 10 | 1465 | 1234 | 0 | 84.2% | 100.0% | 3.5 | 2.8 | 231 | - | GOLDEN |
| qpeexact_5 | 5 | 13 | 1377 | 925 | 0 | 67.2% | 100.0% | 3.1 | 2.3 | 452 | - | analytic/deterministic |
| qpeinexact_5 | 5 | 13 | 1377 | 672 | 449 | 48.8% | 59.9% | 3.4 | 2.8 | 256 | weak_assertion_fully_blind: 255, weak_assertion_phase_blind: 194 | analytic/deterministic |
| vqe_real_amp_5 | 5 | 12 | 1509 | 1443 | 0 | 95.6% | 100.0% | 3.5 | 3.2 | 66 | - | GOLDEN |
| wstate_5 | 5 | 10 | 995 | 856 | 0 | 86.0% | 100.0% | 1.8 | 1.2 | 139 | - | analytic/deterministic |
| ae_6 | 6 | 92 | 13240 | 11785 | 0 | 89.0% | 100.0% | 95.2 | 94.5 | 1455 | - | GOLDEN |
| bv_6 | 6 | 4 | 625 | 402 | 0 | 64.3% | 100.0% | 1.2 | 0.7 | 223 | - | analytic/deterministic |
| dj_6 | 6 | 9 | 1247 | 497 | 402 | 39.9% | 55.3% | 2.3 | 1.8 | 348 | weak_assertion_fully_blind: 379, weak_assertion_phase_blind: 23 | analytic/deterministic |
| ghz_6 | 6 | 6 | 414 | 330 | 0 | 79.7% | 100.0% | 1.0 | 0.3 | 84 | - | analytic/deterministic |
| graphstate_6 | 6 | 4 | 750 | 603 | 0 | 80.4% | 100.0% | 1.5 | 0.9 | 147 | - | analytic/deterministic |
| grover_6 | 6 | 337 | 35358 | 33883 | 279 | 95.8% | 99.2% | 783.0 | 782.8 | 1196 | weak_assertion_phase_blind: 279 | analytic/deterministic |
| qaoa_6 | 6 | 10 | 1802 | 1609 | 0 | 89.3% | 100.0% | 10.4 | 9.1 | 193 | - | GOLDEN |
| qft_6 | 6 | 12 | 2031 | 1112 | 0 | 54.8% | 100.0% | 4.7 | 4.1 | 919 | - | analytic/deterministic |
| qftentangled_6 | 6 | 14 | 2561 | 2353 | 0 | 91.9% | 100.0% | 7.9 | 8.0 | 208 | - | analytic/deterministic |
| qnn_6 | 6 | 11 | 2057 | 1720 | 0 | 83.6% | 100.0% | 5.1 | 4.7 | 337 | - | GOLDEN |
| qpeexact_6 | 6 | 14 | 2121 | 1306 | 0 | 61.6% | 100.0% | 4.8 | 4.3 | 815 | - | analytic/deterministic |
| qpeinexact_6 | 6 | 16 | 2258 | 1339 | 529 | 59.3% | 71.7% | 5.8 | 4.9 | 390 | weak_assertion_fully_blind: 241, weak_assertion_phase_blind: 288 | analytic/deterministic |
| vqe_real_amp_6 | 6 | 13 | 2119 | 2027 | 0 | 95.7% | 100.0% | 5.2 | 4.9 | 92 | - | GOLDEN |
| wstate_6 | 6 | 12 | 1419 | 1227 | 0 | 86.5% | 100.0% | 2.4 | 1.9 | 192 | - | analytic/deterministic |
| ae_7 | 7 | 111 | 20048 | 17852 | 0 | 89.0% | 100.0% | 169.4 | 168.0 | 2196 | - | GOLDEN |
| bv_7 | 7 | 5 | 889 | 556 | 0 | 62.5% | 100.0% | 1.4 | 0.9 | 333 | - | analytic/deterministic |
| dj_7 | 7 | 10 | 1711 | 660 | 561 | 38.6% | 54.1% | 3.2 | 3.0 | 490 | weak_assertion_fully_blind: 535, weak_assertion_phase_blind: 26 | analytic/deterministic |
| ghz_7 | 7 | 7 | 535 | 423 | 0 | 79.1% | 100.0% | 1.0 | 0.4 | 112 | - | analytic/deterministic |
| graphstate_7 | 7 | 4 | 973 | 776 | 0 | 79.8% | 100.0% | 2.0 | 1.4 | 197 | - | analytic/deterministic |
| grover_7 | 7 | 815 | - | - | - | - | - | - | - | - | failed: no estimate | analytic/deterministic |
| qaoa_7 | 7 | 16 | 3245 | 2926 | 0 | 90.2% | 100.0% | 28.2 | 26.4 | 319 | - | GOLDEN |
| qft_7 | 7 | 14 | 3148 | 1686 | 0 | 53.6% | 100.0% | 8.5 | 7.9 | 1462 | - | analytic/deterministic |
| qftentangled_7 | 7 | 16 | 3888 | 3589 | 0 | 92.3% | 100.0% | 14.6 | 14.1 | 299 | - | analytic/deterministic |
| qnn_7 | 7 | 12 | 2747 | 2284 | 0 | 83.1% | 100.0% | 7.7 | 6.9 | 463 | - | GOLDEN |
| qpeexact_7 | 7 | 15 | 3356 | 1936 | 0 | 57.7% | 100.0% | 8.6 | 8.0 | 1420 | - | analytic/deterministic |
| qpeinexact_7 | 7 | 19 | 3700 | 2012 | 1100 | 54.4% | 64.7% | 11.6 | 10.4 | 588 | weak_assertion_fully_blind: 611, weak_assertion_phase_blind: 489 | analytic/deterministic |
| vqe_real_amp_7 | 7 | 14 | 2827 | 2705 | 0 | 95.7% | 100.0% | 8.2 | 7.5 | 122 | - | GOLDEN |
| wstate_7 | 7 | 14 | 1915 | 1662 | 0 | 86.8% | 100.0% | 3.5 | 3.1 | 253 | - | analytic/deterministic |
| ae_8 | 8 | 130 | 28091 | 24997 | 0 | 89.0% | 100.0% | 283.7 | 283.4 | 3094 | - | GOLDEN |
| bv_8 | 8 | 5 | 1084 | 677 | 0 | 62.5% | 100.0% | 1.8 | 1.2 | 407 | - | analytic/deterministic |
| dj_8 | 8 | 11 | 2245 | 843 | 746 | 37.6% | 53.1% | 4.5 | 4.0 | 656 | weak_assertion_fully_blind: 717, weak_assertion_phase_blind: 29 | analytic/deterministic |
| ghz_8 | 8 | 8 | 670 | 526 | 0 | 78.5% | 100.0% | 1.1 | 0.6 | 144 | - | analytic/deterministic |
| graphstate_8 | 8 | 5 | 1224 | 967 | 0 | 79.0% | 100.0% | 2.8 | 2.1 | 257 | - | analytic/deterministic |
| grover_8 | 8 | 1294 | - | - | - | - | - | - | - | - | failed: no estimate | analytic/deterministic |
| qaoa_8 | 8 | 20 | 4220 | 3796 | 0 | 90.0% | 100.0% | 43.3 | 40.5 | 424 | - | GOLDEN |
| qft_8 | 8 | 16 | 4908 | 2578 | 0 | 52.5% | 100.0% | 15.8 | 15.1 | 2330 | - | analytic/deterministic |
| qftentangled_8 | 8 | 18 | 5924 | 5499 | 0 | 92.8% | 100.0% | 28.2 | 27.3 | 425 | - | analytic/deterministic |
| qnn_8 | 8 | 13 | 3535 | 2926 | 0 | 82.8% | 100.0% | 10.9 | 10.1 | 609 | - | GOLDEN |
| qpeexact_8 | 8 | 22 | 5477 | 3515 | 0 | 64.2% | 100.0% | 17.3 | 16.9 | 1962 | - | analytic/deterministic |
| qpeinexact_8 | 8 | 22 | 5477 | 3164 | 1500 | 57.8% | 67.8% | 20.5 | 24.3 | 813 | weak_assertion_fully_blind: 755, weak_assertion_phase_blind: 745 | analytic/deterministic |
| vqe_real_amp_8 | 8 | 15 | 3633 | 3477 | 0 | 95.7% | 100.0% | 11.8 | 10.8 | 156 | - | GOLDEN |
| wstate_8 | 8 | 16 | 2483 | 2161 | 0 | 87.0% | 100.0% | 4.7 | 4.4 | 322 | - | analytic/deterministic |
| ae_10 | 10 | 173 | 53134 | 47485 | 0 | 89.4% | 100.0% | 726.3 | 730.3 | 5649 | - | GOLDEN |
| bv_10 | 10 | 6 | 1663 | 1017 | 0 | 61.2% | 100.0% | 2.9 | 2.1 | 646 | - | analytic/deterministic |
| dj_10 | 10 | 13 | 3369 | 1216 | 1143 | 36.1% | 51.5% | 10.4 | 10.7 | 1010 | weak_assertion_fully_blind: 1108, weak_assertion_phase_blind: 35 | analytic/deterministic |
| ghz_10 | 10 | 10 | 982 | 762 | 0 | 77.6% | 100.0% | 1.7 | 1.0 | 220 | - | analytic/deterministic |
| graphstate_10 | 10 | 6 | 1810 | 1427 | 0 | 78.8% | 100.0% | 3.6 | 2.9 | 383 | - | analytic/deterministic |
| grover_10 | 10 | 3833 | - | - | - | - | - | - | - | - | failed: no estimate | analytic/deterministic |
| qaoa_10 | 10 | 26 | 9508 | 8524 | 0 | 89.7% | 100.0% | 164.7 | 153.1 | 984 | - | GOLDEN |
| qft_10 | 10 | 20 | 10125 | 5160 | 0 | 51.0% | 100.0% | 41.1 | 40.8 | 4965 | - | analytic/deterministic |
| qftentangled_10 | 10 | 22 | 11859 | 11103 | 0 | 93.6% | 100.0% | 62.7 | 61.4 | 756 | - | analytic/deterministic |
| qnn_10 | 10 | 15 | 5405 | 4444 | 0 | 82.2% | 100.0% | 17.4 | 18.4 | 961 | - | GOLDEN |
| qpeexact_10 | 10 | 24 | 10646 | 6010 | 0 | 56.5% | 100.0% | 47.6 | 46.3 | 4636 | - | analytic/deterministic |
| qpeinexact_10 | 10 | 28 | 11244 | 6264 | 3514 | 55.7% | 64.1% | 61.7 | 71.2 | 1466 | weak_assertion_fully_blind: 1887, weak_assertion_phase_blind: 1627 | analytic/deterministic |
| vqe_real_amp_10 | 10 | 17 | 5539 | 5303 | 0 | 95.7% | 100.0% | 21.2 | 18.8 | 236 | - | GOLDEN |
| wstate_10 | 10 | 20 | 3835 | 3351 | 0 | 87.4% | 100.0% | 8.8 | 8.3 | 484 | - | analytic/deterministic |
| ae_12 | 12 | 211 | - | - | - | - | - | - | 1919.8 | - | skipped: estimate 32 min | GOLDEN |
| bv_12 | 12 | 7 | 2362 | 1422 | 0 | 60.2% | 100.0% | 5.5 | 4.9 | 940 | - | analytic/deterministic |
| dj_12 | 12 | 14 | 4717 | 1655 | 1622 | 35.1% | 50.5% | 27.8 | 29.2 | 1440 | weak_assertion_fully_blind: 1594, weak_assertion_phase_blind: 28 | analytic/deterministic |
| ghz_12 | 12 | 12 | 1350 | 1038 | 0 | 76.9% | 100.0% | 2.6 | 1.9 | 312 | - | analytic/deterministic |
| graphstate_12 | 12 | 6 | 2508 | 1960 | 0 | 78.1% | 100.0% | 7.7 | 7.3 | 548 | - | analytic/deterministic |
| grover_12 | 12 | 10125 | - | - | - | - | - | - | - | - | failed: no estimate | analytic/deterministic |
| qaoa_12 | 12 | 31 | 15792 | 14002 | 0 | 88.7% | 100.0% | 444.9 | 411.8 | 1790 | - | GOLDEN |
| qft_12 | 12 | 24 | 18714 | 9319 | 0 | 49.8% | 100.0% | 127.6 | 127.1 | 9395 | - | analytic/deterministic |
| qftentangled_12 | 12 | 26 | 21446 | 20221 | 0 | 94.3% | 100.0% | 192.4 | 213.3 | 1225 | - | analytic/deterministic |
| qnn_12 | 12 | 17 | 7667 | 6274 | 0 | 81.8% | 100.0% | 37.9 | 36.5 | 1393 | - | GOLDEN |
| qpeexact_12 | 12 | 32 | 20232 | 11890 | 0 | 58.8% | 100.0% | 159.3 | 158.9 | 8342 | - | analytic/deterministic |
| qpeinexact_12 | 12 | 34 | 20639 | 11283 | 6959 | 54.7% | 61.9% | 217.7 | 207.8 | 2397 | weak_assertion_fully_blind: 3690, weak_assertion_phase_blind: 3269 | analytic/deterministic |
| vqe_real_amp_12 | 12 | 19 | 7837 | 7505 | 0 | 95.8% | 100.0% | 40.2 | 39.5 | 332 | - | GOLDEN |
| wstate_12 | 12 | 24 | 5475 | 4797 | 0 | 87.6% | 100.0% | 17.5 | 17.0 | 678 | - | analytic/deterministic |

## QASMBench

| circuit | qubits | depth | mutants generated | killed | survived | raw score | effective score | runtime (s) | estimate (s) | filtered | survivor diagnosis | test type |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| deutsch_n2 | 2 | 4 | 133 | 103 | 0 | 77.4% | 100.0% | 0.8 | 0.1 | 30 | - | GOLDEN |
| dnn_n2 | 2 | 266 | 10142 | 9714 | 0 | 95.8% | 100.0% | 171.8 | 177.1 | 428 | - | GOLDEN |
| grover_n2 | 2 | 11 | 380 | 314 | 0 | 82.6% | 100.0% | 1.0 | 0.4 | 66 | - | analytic/deterministic |
| iswap_n2 | 2 | 7 | 233 | 180 | 0 | 77.3% | 100.0% | 0.8 | 0.2 | 53 | - | analytic/deterministic |
| quantumwalks_n2 | 2 | 23 | 891 | 816 | 7 | 91.6% | 99.1% | 2.7 | 2.0 | 68 | weak_assertion_fully_blind: 1, weak_assertion_phase_blind: 6 | GOLDEN |
| basis_change_n3 | 3 | 65 | 3464 | 2738 | 0 | 79.0% | 100.0% | 17.1 | 16.7 | 726 | - | analytic/deterministic |
| fredkin_n3 | 3 | 11 | 719 | 533 | 0 | 74.1% | 100.0% | 1.5 | 1.0 | 186 | - | analytic/deterministic |
| linearsolver_n3 | 3 | 18 | 819 | 714 | 0 | 87.2% | 100.0% | 1.9 | 1.4 | 105 | - | GOLDEN |
| qaoa_n3 | 3 | 11 | 549 | 480 | 0 | 87.4% | 100.0% | 1.4 | 0.8 | 69 | - | GOLDEN |
| teleportation_n3 | 3 | 6 | 275 | 221 | 0 | 80.4% | 100.0% | 0.9 | 0.3 | 54 | - | GOLDEN |
| toffoli_n3 | 3 | 12 | 657 | 471 | 0 | 71.7% | 100.0% | 1.4 | 0.7 | 186 | - | analytic/deterministic |
| wstate_n3 | 3 | 16 | 720 | 577 | 0 | 80.1% | 100.0% | 1.5 | 0.9 | 143 | - | analytic/deterministic |
| adder_n4 | 4 | 11 | 1039 | 677 | 0 | 65.2% | 100.0% | 1.9 | 1.3 | 362 | - | analytic/deterministic |
| basis_trotter_n4 | 4 | 1102 | - | - | - | - | - | - | - | - | failed: no estimate | analytic/deterministic |
| bell_n4 | 4 | 21 | 2560 | 2213 | 0 | 86.4% | 100.0% | 8.4 | 7.8 | 347 | - | GOLDEN |
| cat_state_n4 | 4 | 4 | 214 | 174 | 0 | 81.3% | 100.0% | 0.8 | 0.2 | 40 | - | analytic/deterministic |
| hs4_n4 | 4 | 9 | 1012 | 740 | 0 | 73.1% | 100.0% | 1.9 | 1.3 | 272 | - | analytic/deterministic |
| qft_n4 | 4 | 22 | 1646 | 1039 | 0 | 63.1% | 100.0% | 3.8 | 3.3 | 607 | - | GOLDEN |
| qrng_n4 | 4 | 1 | 136 | 48 | 54 | 35.3% | 47.1% | 0.8 | 0.1 | 34 | weak_assertion_phase_blind: 54 | analytic/deterministic |
| variational_n4 | 4 | 33 | 2414 | 2014 | 0 | 83.4% | 100.0% | 7.3 | 6.5 | 400 | - | GOLDEN |
| vqe_n4 | 4 | 27 | 3141 | 2867 | 0 | 91.3% | 100.0% | 12.7 | 11.9 | 274 | - | GOLDEN |
| error_correctiond3_n5 | 5 | 77 | 5831 | 5140 | 0 | 88.1% | 100.0% | 25.7 | 24.7 | 691 | - | GOLDEN |
| lpn_n5 | 5 | 4 | 479 | 379 | 0 | 79.1% | 100.0% | 1.2 | 0.6 | 100 | - | GOLDEN |
| pea_n5 | 5 | 83 | 5865 | 4790 | 0 | 81.7% | 100.0% | 24.0 | 23.6 | 1075 | - | analytic/deterministic |
| qec_en_n5 | 5 | 17 | 1243 | 975 | 0 | 78.4% | 100.0% | 2.8 | 2.0 | 268 | - | GOLDEN |
| qaoa_n6 | 6 | 197 | 41682 | 35982 | 0 | 86.3% | 100.0% | 789.9 | 796.0 | 5700 | - | GOLDEN |
| simon_n6 | 6 | 8 | 953 | 814 | 0 | 85.4% | 100.0% | 1.9 | 1.3 | 139 | - | GOLDEN |
| hhl_n7 | 7 | 550 | 59620 | 54603 | 0 | 91.6% | 100.0% | 1501.5 | 1499.8 | 5017 | - | GOLDEN |
| sat_n7 | 7 | 21 | 3671 | 2910 | 0 | 79.3% | 100.0% | 8.4 | 8.8 | 761 | - | GOLDEN |
| dnn_n8 | 8 | 300 | - | - | - | - | - | - | - | - | failed: no estimate | GOLDEN |
| qpe_n9 | 9 | 70 | 9174 | 7711 | 0 | 84.1% | 100.0% | 45.1 | 46.0 | 1463 | - | GOLDEN |
| adder_n10 | 10 | 23 | 3838 | 1873 | 0 | 48.8% | 100.0% | 7.1 | 6.4 | 1965 | - | analytic/deterministic |
| ising_n10 | 10 | 70 | 37608 | 34382 | 0 | 91.4% | 100.0% | 683.0 | 690.4 | 3226 | - | GOLDEN |
| sat_n11 | 11 | 50 | 13079 | 10242 | 0 | 78.3% | 100.0% | 61.6 | 63.8 | 2837 | - | GOLDEN |
| multiply_n13 | 13 | 7 | 2155 | 1109 | 0 | 51.5% | 100.0% | 6.6 | 6.1 | 1046 | - | analytic/deterministic |
| bv_n14 | 14 | 16 | 4609 | 3189 | 34 | 69.2% | 98.9% | 41.7 | 38.8 | 1386 | weak_assertion_fully_blind: 2, weak_assertion_phase_blind: 32 | analytic/deterministic |
| multiplier_n15 | 15 | 48 | - | - | - | - | - | - | - | - | skipped: estimate phase (mutant generation+filtering+timing) alone exceeded 30 min | analytic/deterministic |
| bigadder_n18 | 18 | 36 | 12826 | 5221 | 7528 | 40.7% | 41.0% | 1220.4 | 1225.3 | 77 | undetermined: 7528 | analytic/deterministic |
| bv_n19 | 19 | 21 | 8259 | 5669 | 2534 | 68.6% | 69.1% | 817.5 | 920.3 | 56 | undetermined: 2534 | analytic/deterministic |
| qram_n20 | 20 | 23 | - | - | - | - | - | - | 1931.0 | - | skipped: estimate 32 min | analytic/deterministic |
| cat_state_n22 | 22 | 22 | 4030 | 3018 | 990 | 74.9% | 75.3% | 1350.8 | 1551.9 | 22 | undetermined: 990 | analytic/deterministic |
| ghz_state_n23 | 23 | 23 | - | - | - | - | - | - | 2624.3 | - | skipped: estimate 44 min | analytic/deterministic |
| bb84_n8 | 8 | - | - | - | - | - | - | - | - | - | incompatible with qtest (unitary-only): mid-circuit measurement | - |
| bwt_n21 | 21 | - | - | - | - | - | - | - | - | - | incompatible with qtest (unitary-only): reset | - |
| cc_n12 | 12 | - | - | - | - | - | - | - | - | - | incompatible with qtest (unitary-only): if_else | - |
| dnn_n16 | 16 | - | - | - | - | - | - | - | - | - | failed: no test written (>14 qubits, no analytic property, golden too large) | - |
| factor247_n15 | 15 | - | - | - | - | - | - | - | - | - | skipped: 660573 gates in the raw circuit (> 20000; transpile + mutant generation infeasible within the 30 min rule, no estimate attempted) | - |
| gcm_n13 | ? | - | - | - | - | - | - | - | - | - | out of scope: no .qasm file in benchmark directory | - |
| hhl_n10 | ? | - | - | - | - | - | - | - | - | - | failed: qasm2 load error: "hhl_n10.qasm:186801,8: 'q' is not defined in this scope" | - |
| hhl_n14 | ? | - | - | - | - | - | - | - | - | - | failed: qasm2 load error: "hhl_n14.qasm:3726512,8: 'q' is not defined in this scope" | - |
| inverseqft_n4 | 4 | - | - | - | - | - | - | - | - | - | incompatible with qtest (unitary-only): if_else | - |
| ipea_n2 | 2 | - | - | - | - | - | - | - | - | - | incompatible with qtest (unitary-only): if_else, reset | - |
| ising_n26 | 26 | - | - | - | - | - | - | - | - | - | out of scope: 26 qubits > 24 simulation limit | - |
| knn_n25 | 25 | - | - | - | - | - | - | - | - | - | out of scope: 25 qubits > 24 simulation limit | - |
| qec9xz_n17 | 17 | - | - | - | - | - | - | - | - | - | failed: no test written (>14 qubits, no analytic property, golden too large) | - |
| qec_sm_n5 | 5 | - | - | - | - | - | - | - | - | - | incompatible with qtest (unitary-only): if_else | - |
| qf21_n15 | 15 | - | - | - | - | - | - | - | - | - | failed: no test written (>14 qubits, no analytic property, golden too large) | - |
| qft_n18 | 18 | - | - | - | - | - | - | - | - | - | failed: no test written (>14 qubits, no analytic property, golden too large) | - |
| seca_n11 | 11 | - | - | - | - | - | - | - | - | - | incompatible with qtest (unitary-only): mid-circuit measurement | - |
| shor_n5 | 5 | - | - | - | - | - | - | - | - | - | incompatible with qtest (unitary-only): if_else, reset | - |
| square_root_n18 | 18 | - | - | - | - | - | - | - | - | - | incompatible with qtest (unitary-only): reset | - |
| swap_test_n25 | 25 | - | - | - | - | - | - | - | - | - | out of scope: 25 qubits > 24 simulation limit | - |
| vqe_n24 | 24 | - | - | - | - | - | - | - | - | - | skipped: 2306096 gates in the raw circuit (> 20000; transpile + mutant generation infeasible within the 30 min rule, no estimate attempted) | - |
| vqe_uccsd_n4 | ? | - | - | - | - | - | - | - | - | - | failed: qasm2 load error: "vqe_uccsd_n4.qasm:225,8: 'q' is not defined in this scope" | - |
| vqe_uccsd_n6 | ? | - | - | - | - | - | - | - | - | - | failed: qasm2 load error: "vqe_uccsd_n6.qasm:2286,8: 'q' is not defined in this scope" | - |
| vqe_uccsd_n8 | ? | - | - | - | - | - | - | - | - | - | failed: qasm2 load error: "vqe_uccsd_n8.qasm:10813,8: 'q' is not defined in this scope" | - |
| wstate_n27 | 27 | - | - | - | - | - | - | - | - | - | out of scope: 27 qubits > 24 simulation limit | - |

## Bugs4Q

| pair | mutants generated | killed | survived | raw | effective | runtime (s) | test on fixed | test on buggy | mutants operator-equivalent to buggy | mutants state-equivalent to buggy from \|0..0> | survivor diagnosis |
|---|---|---|---|---|---|---|---|---|---|---|---|
| b08 | 91 | 91 | 0 | 100.0% | 100.0% | 0.6 | pass | fail | 0 | 56 | - |
| b23 | 155 | 71 | 0 | 45.8% | 100.0% | 0.7 | pass | fail | 1 | 4 | - |
| b24 | 91 | 73 | 0 | 80.2% | 100.0% | 0.6 | pass | fail | 1 | 2 | - |
| b25 | 510 | 378 | 0 | 74.1% | 100.0% | 1.4 | pass | fail | 0 | 0 | - |
| b40 | 573 | 93 | 270 | 16.2% | 25.6% | 1.1 | pass | fail | 0 | 0 | weak_assertion_phase_blind: 270 |
| b43 | 91 | 71 | 0 | 78.0% | 100.0% | 0.6 | pass | fail | 0 | 2 | - |


### How to read the diagnosis column
Counts of survivor reasons as reported by qtest (`weak_assertion_fully_blind`, `weak_assertion_phase_blind`, `undetermined` = circuit wider than qtest's simulation limit, etc.). `filtered` = mutants removed before execution by qtest (duplicates, equivalent circuits, global-phase, input-masked); raw score = killed/generated, effective = killed/executed.

### Bugs4Q: triage of all pairs
Pair numbers follow the order of the tables in the Bugs4Q README (Qiskit pairs 1-43). Tested pairs are b08 (#8), b23 (#23), b24 (#24), b25 (#25), b40 (#40), b43 (#43); ports are in `tests/benchmarks/_bugs4q.py`, tests in `tests/benchmarks/test_bugs4q_*.py`, buggy-version check in `results/raw/bugs4q/buggy_check.json`.
Notes: "state-equivalent from |0..0>" is weak evidence (for b08 both circuits act trivially on |000>). b25's spec is taken from the fixed script (the fixed version computes the DFT matrix F where the buggy one computes F^-1), so it is not independent. b43's bug is in the input-state label, not the circuit, so circuit mutation cannot reproduce it by design.

| # | pair | status | reason |
|---|---|---|---|
| 1 | Terra #5098 | incompatible | API error (`ctrl_state` / `label` arguments), no circuit semantics |
| 2 | Terra #356 | incompatible | `QuantumProgram`/IBMQ API removed; backend execution |
| 3 | Terra #537 | incompatible | Aer noise-parameter dict, not a circuit |
| 4 | Terra #596 | incompatible | result API (`get_data`) on empty circuit |
| 5 | Terra #1446 | incompatible | `from_qasm_str` usage |
| 6 | Terra #1985 | incompatible | transpiler passes / backend coupling map |
| 7 | Terra #3799 | incompatible | DAG substitution of controlled gates (transpiler) |
| 8 | Terra #5580 | tested (b08) | crz control/target qubits |
| 9 | Terra #5249 | incompatible | pulse API |
| 10 | Terra #4144 | incompatible | deprecated u1 / decompose API |
| 11 | Terra #6892 | incompatible | `assign_parameters(inplace)` parameter tracking |
| 12 | Terra #6571 | incompatible | `measure_all` register naming |
| 13 | Terra #6540 | incompatible | `append` of circuit vs gate; `control()` API |
| 14 | Terra #6255 | incompatible | opflow expectation conversion (removed API) |
| 15 | Terra #7032 | incompatible | opflow gradient (README links buggy as fixed; used `7032_Fixed`) |
| 16 | Aer #135 | incompatible | statevector simulator with measurement; backend behaviour |
| 17 | Aer #664 | incompatible | classical-bit mapping of measurements only |
| 18 | Aer #1192 | incompatible | pulse simulator |
| 19 | SO teleportation | incompatible | mid-circuit measurement + feed-forward (not unitary) |
| 20 | SO draw ZZFeatureMap | incompatible | drawing |
| 21 | SO draw mpl | incompatible | drawing |
| 22 | SO name conflict | incompatible | drawing / IPython magic |
| 23 | SO ccx order | tested (b23) | leading `reset` on fresh qubits dropped (no-op) |
| 24 | SO 2 entangled qubits | tested (b24) | H vs X |
| 25 | SO QFT | tested (b25) | spec from fixed version |
| 26 | SE plot histogram | incompatible | plotting |
| 27 | SE QPE | excluded | ported both versions; textbook phase theta*2^3=6.24 but the fixed circuit peaks at index 2 (p=0.48) and buggy at index 3 (p=0.83): no independent spec consistent with the fixed script |
| 28 | SE ccx | incompatible | Python `if` on a qubit (no circuit semantics) |
| 29 | SE random gates | incompatible | Python API misuse |
| 30 | SE layout | incompatible | initial_layout / device mapping |
| 31 | SE c_if | incompatible | classical-conditional syntax |
| 32 | SE wait gate | incompatible | removed `wait` instruction |
| 33 | SE Grover | excluded | ported both versions; the fixed script's ancillas are not returned to |0> in my port (P(anc=000)=0.035) and its success probability (0.359) differs from the textbook value (0.031 for 2 iterations, M=5/N=16); could be a port error, not resolved |
| 34 | SE two measurements | incompatible | classical-register usage |
| 35 | SE parallel circuits | incompatible | removed `compile` API |
| 36 | SE amplitudes | incompatible | result retrieval API |
| 37 | SE measurement order | incompatible | classical-bit mapping |
| 38 | SE threads | incompatible | Aer thread options |
| 39 | SE save_statevector | incompatible | Aer API |
| 40 | SE page9 | tested (b40) | missing Hadamards |
| 41 | SE initialize | incompatible | `initialize` / reset (non-unitary) |
| 42 | SE iden | incompatible | renamed attribute |
| 43 | SE_2 Bell q-sphere | tested (b43) | input-state label (not a circuit bug) |
| 44-52 | Q#(2) and Cirq(7) | out of scope | not Qiskit |
| - | `Program/*.py` (6 files) | out of scope | single buggy programs, no buggy/fixed pair in the README table |

## Tool comparison (subset: MQT 3-5 qubits + QASMBench <=5 qubits, <=400 gates; same test function judges every tool's mutants)

Cells: qtest = generated / killed / survived / raw / effective / wall; Muskit = generated / killed / survived / killed-over-generated / errors / gen+judge time; QMutPy = all / killed / survived / incompetent / timeout / score / wall.

| circuit | qtest | Muskit | QMutPy |
|---|---|---|---|
| mqt_ghz_3 | 135 / 111 / 0 / 82.2% / 100.0% / 0.7s | 136 / 89 / 47 / 65.4% / 0 err / 0.0s | 75 / 34 / 0 / 39 inc / 2 to / 100.0% / 11.6s |
| mqt_ghz_4 | 214 / 174 / 0 / 81.3% / 100.0% / 0.8s | 179 / 121 / 58 / 67.6% / 0 err / 0.1s | 102 / 46 / 0 / 53 inc / 3 to / 100.0% / 16.3s |
| mqt_ghz_5 | 307 / 247 / 0 / 80.5% / 100.0% / 0.8s | 222 / 152 / 70 / 68.5% / 0 err / 0.1s | 129 / 58 / 0 / 67 inc / 4 to / 100.0% / 21.5s |
| mqt_wstate_3 | 363 / 306 / 0 / 84.3% / 100.0% / 1.0s | 308 / 308 / 0 / 100.0% / 0 err / 0.1s | 237 / 105 / 1 / 123 inc / 8 to / 99.1% / 42.4s |
| mqt_wstate_4 | 643 / 549 / 0 / 85.4% / 100.0% / 1.3s | 437 / 437 / 0 / 100.0% / 0 err / 0.2s | 345 / 153 / 1 / 179 inc / 12 to / 99.4% / 63.1s |
| mqt_wstate_5 | 995 / 856 / 0 / 86.0% / 100.0% / 1.8s | 566 / 566 / 0 / 100.0% / 0 err / 0.3s | 453 / 201 / 1 / 235 inc / 16 to / 99.5% / 84.0s |
| mqt_graphstate_3 | 249 / 205 / 0 / 82.3% / 100.0% / 0.9s | 222 / 152 / 70 / 68.5% / 0 err / 0.1s | 144 / 66 / 0 / 75 inc / 3 to / 100.0% / 16.6s |
| mqt_graphstate_4 | 388 / 315 / 0 / 81.2% / 100.0% / 1.1s | 296 / 209 / 87 / 70.6% / 0 err / 0.1s | 192 / 88 / 0 / 100 inc / 4 to / 100.0% / 21.9s |
| mqt_graphstate_5 | 555 / 445 / 0 / 80.2% / 100.0% / 1.3s | 370 / 256 / 114 / 69.2% / 0 err / 0.2s | 240 / 110 / 0 / 125 inc / 5 to / 100.0% / 27.5s |
| mqt_bv_3 | 189 / 129 / 0 / 68.3% / 100.0% / 0.8s | 236 / 136 / 100 / 57.6% / 0 err / 0.1s | 132 / 61 / 1 / 69 inc / 1 to / 98.4% / 6.5s |
| mqt_bv_4 | 286 / 192 / 0 / 67.1% / 100.0% / 0.8s | 317 / 182 / 135 / 57.4% / 0 err / 0.1s | 174 / 81 / 1 / 91 inc / 1 to / 98.8% / 6.9s |
| mqt_bv_5 | 479 / 310 / 0 / 64.7% / 100.0% / 1.1s | 422 / 247 / 175 / 58.5% / 0 err / 0.2s | 243 / 113 / 1 / 127 inc / 2 to / 99.1% / 12.5s |
| mqt_dj_3 | 387 / 178 / 113 / 46.0% / 61.2% / 0.9s | 415 / 184 / 231 / 44.3% / 0 err / 0.2s | 264 / 89 / 35 / 138 inc / 2 to / 72.2% / 12.6s |
| mqt_dj_4 | 599 / 262 / 181 / 43.7% / 59.1% / 1.3s | 520 / 236 / 284 / 45.4% / 0 err / 0.2s | 333 / 117 / 39 / 174 inc / 3 to / 75.5% / 18.2s |
| mqt_dj_5 | 853 / 356 / 267 / 41.7% / 57.1% / 1.7s | 625 / 287 / 338 / 45.9% / 0 err / 0.4s | 402 / 145 / 43 / 210 inc / 4 to / 77.6% / 24.0s |
| mqt_qft_3 | 286 / 175 / 0 / 61.2% / 100.0% / 0.9s | 174 / 97 / 77 / 55.7% / 0 err / 0.1s | 159 / 64 / 11 / 83 inc / 1 to / 85.5% / 6.8s |
| mqt_qft_4 | 654 / 381 / 0 / 58.3% / 100.0% / 1.5s | 248 / 143 / 105 / 57.7% / 0 err / 0.1s | 276 / 111 / 19 / 144 inc / 2 to / 85.6% / 12.8s |
| mqt_qft_5 | 1145 / 645 / 0 / 56.3% / 100.0% / 2.6s | 298 / 173 / 125 / 58.1% / 0 err / 0.2s | 389 / 161 / 23 / 203 inc / 2 to / 87.6% / 13.5s |
| mqt_qftentangled_3 | 414 / 373 / 0 / 90.1% / 100.0% / 1.3s | 253 / 199 / 54 / 78.7% / 0 err / 0.1s | 234 / 109 / 0 / 122 inc / 3 to / 100.0% / 17.5s |
| mqt_qftentangled_4 | 882 / 801 / 0 / 90.8% / 100.0% / 2.1s | 351 / 281 / 70 / 80.1% / 0 err / 0.3s | 378 / 176 / 0 / 197 inc / 5 to / 100.0% / 28.6s |
| mqt_qftentangled_5 | 1499 / 1368 / 0 / 91.3% / 100.0% / 3.9s | 425 / 343 / 82 / 80.7% / 0 err / 0.4s | 518 / 242 / 0 / 270 inc / 6 to / 100.0% / 35.0s |
| mqt_qpeexact_3 | 292 / 192 / 0 / 65.8% / 100.0% / 0.9s | 236 / 149 / 87 / 63.1% / 0 err / 0.1s | 178 / 79 / 5 / 93 inc / 1 to / 94.1% / 7.0s |
| mqt_qpeexact_4 | 545 / 337 / 0 / 61.8% / 100.0% / 1.2s | 317 / 193 / 124 / 60.9% / 0 err / 0.2s | 266 / 119 / 7 / 139 inc / 1 to / 94.5% / 7.7s |
| mqt_qpeexact_5 | 1377 / 925 / 0 / 67.2% / 100.0% / 3.1s | 422 / 273 / 149 / 64.7% / 0 err / 0.4s | 473 / 214 / 10 / 247 inc / 2 to / 95.6% / 14.3s |
| mqt_qpeinexact_3 | 350 / 86 / 183 / 24.6% / 32.0% / 1.1s | 236 / 75 / 161 / 31.8% / 0 err / 0.1s | 201 / 51 / 44 / 105 inc / 1 to / 54.2% / 7.3s |
| mqt_qpeinexact_4 | 699 / 299 / 255 / 42.8% / 54.0% / 1.6s | 317 / 125 / 192 / 39.4% / 0 err / 0.2s | 312 / 101 / 47 / 163 inc / 1 to / 68.5% / 8.1s |
| mqt_qpeinexact_5 | 1377 / 672 / 449 / 48.8% / 59.9% / 3.4s | 422 / 193 / 229 / 45.7% / 0 err / 0.4s | 473 / 170 / 54 / 247 inc / 2 to / 76.1% / 14.4s |
| mqt_grover_3 | 814 / 671 / 0 / 82.4% / 100.0% / 1.9s | 735 / 544 / 191 / 74.0% / 0 err / 0.5s | 566 / 246 / 15 / 295 inc / 10 to / 94.5% / 55.1s |
| mqt_grover_4 | 5943 / 5467 / 91 / 92.0% / 98.4% / 29.3s | 3276 / 2841 / 435 / 86.7% / 0 err / 9.1s | 2978 / 1340 / 32 / 1552 inc / 54 to / 97.8% / 300.4s |
| mqt_grover_5 | 28533 / 27644 / 185 / 96.9% / 99.3% / 464.0s | 12094 / 10822 / 1272 / 89.5% / 0 err / 121.2s | failed: timeout |
| mqt_qaoa_3 | 393 / 354 / 0 / 90.1% / 100.0% / 1.6s | 424 / 339 / 85 / 80.0% / 8 err / 0.4s | 317 / 146 / 0 / 165 inc / 6 to / 100.0% / 33.1s |
| mqt_qaoa_4 | 556 / 479 / 0 / 86.2% / 100.0% / 2.1s | 536 / 399 / 137 / 74.4% / 8 err / 0.4s | 392 / 178 / 2 / 204 inc / 8 to / 98.9% / 43.7s |
| mqt_qaoa_5 | 1333 / 1206 / 0 / 90.5% / 100.0% / 7.1s | 824 / 679 / 145 / 82.4% / 24 err / 0.9s | 651 / 302 / 0 / 339 inc / 10 to / 100.0% / 56.1s |
| mqt_vqe_real_amp_3 | 583 / 557 / 0 / 95.5% / 100.0% / 1.4s | 573 / 498 / 75 / 86.9% / 0 err / 0.4s | 486 / 216 / 0 / 252 inc / 18 to / 100.0% / 94.3s |
| mqt_vqe_real_amp_4 | 997 / 953 / 0 / 95.6% / 100.0% / 2.5s | 788 / 686 / 102 / 87.1% / 0 err / 0.7s | 675 / 300 / 0 / 350 inc / 25 to / 100.0% / 130.8s |
| mqt_vqe_real_amp_5 | 1509 / 1443 / 0 / 95.6% / 100.0% / 3.5s | 1003 / 866 / 137 / 86.3% / 0 err / 1.1s | 864 / 384 / 0 / 448 inc / 32 to / 100.0% / 167.7s |
| mqt_qnn_3 | 575 / 496 / 0 / 86.3% / 100.0% / 1.5s | 663 / 533 / 130 / 80.4% / 0 err / 0.5s | 504 / 222 / 6 / 262 inc / 14 to / 97.5% / 74.8s |
| mqt_qnn_4 | 971 / 826 / 0 / 85.1% / 100.0% / 2.2s | 892 / 707 / 185 / 79.3% / 0 err / 0.9s | 681 / 300 / 8 / 354 inc / 19 to / 97.6% / 101.2s |
| mqt_qnn_5 | 1465 / 1234 / 0 / 84.2% / 100.0% / 3.5s | 1121 / 885 / 236 / 78.9% / 0 err / 1.3s | 858 / 378 / 10 / 446 inc / 24 to / 97.6% / 128.0s |
| mqt_ae_3 | 2318 / 2069 / 0 / 89.3% / 100.0% / 8.9s | 2755 / 2413 / 342 / 87.6% / 0 err / 5.5s | 1772 / 740 / 67 / 922 inc / 43 to / 92.1% / 231.2s |
| mqt_ae_4 | 4663 / 4152 / 0 / 89.0% / 100.0% / 22.4s | 4066 / 3574 / 492 / 87.9% / 0 err / 11.7s | 2652 / 1113 / 96 / 1380 inc / 63 to / 92.5% / 340.9s |
| mqt_ae_5 | 8592 / 7669 / 0 / 89.3% / 100.0% / 51.0s | 5453 / 4811 / 642 / 88.2% / 0 err / 21.1s | 3609 / 1521 / 125 / 1878 inc / 85 to / 92.8% / 461.5s |
| qasmbench_adder_n4 | 1039 / 677 / 0 / 65.2% / 100.0% / 1.9s | 595 / 336 / 259 / 56.5% / 0 err / 0.4s | 543 / 189 / 61 / 283 inc / 10 to / 76.5% / 55.1s |
| qasmbench_basis_change_n3 | 3464 / 2738 / 0 / 79.0% / 100.0% / 17.1s | 4807 / 3967 / 840 / 82.5% / 0 err / 14.3s | 3099 / 1279 / 129 / 1612 inc / 79 to / 91.3% / 425.2s |
| qasmbench_bell_n4 | 2560 / 2213 / 0 / 86.4% / 100.0% / 8.4s | 2546 / 2235 / 311 / 87.8% / 0 err / 4.9s | 1641 / 704 / 38 / 853 inc / 46 to / 95.2% / 245.2s |
| qasmbench_cat_state_n4 | 214 / 174 / 0 / 81.3% / 100.0% / 0.8s | 179 / 119 / 60 / 66.5% / 0 err / 0.0s | 102 / 46 / 0 / 53 inc / 3 to / 100.0% / 16.3s |
| qasmbench_deutsch_n2 | 133 / 103 / 0 / 77.4% / 100.0% / 0.8s | 172 / 111 / 61 / 64.5% / 14 err / 0.1s | 111 / 51 / 1 / 58 inc / 1 to / 98.1% / 6.6s |
| qasmbench_error_correctiond3_n5 | 5831 / 5140 / 0 / 88.1% / 100.0% / 25.7s | 3224 / 2660 / 564 / 82.5% / 0 err / 7.9s | 2694 / 1182 / 58 / 1404 inc / 50 to / 95.5% / 278.3s |
| qasmbench_fredkin_n3 | 719 / 533 / 0 / 74.1% / 100.0% / 1.5s | 497 / 316 / 181 / 63.6% / 0 err / 0.2s | 447 / 174 / 32 / 233 inc / 8 to / 85.0% / 44.0s |
| qasmbench_grover_n2 | 380 / 314 / 0 / 82.6% / 100.0% / 1.0s | 484 / 351 / 133 / 72.5% / 36 err / 0.2s | 348 / 157 / 7 / 182 inc / 2 to / 95.8% / 13.4s |
| qasmbench_hs4_n4 | 1012 / 740 / 0 / 73.1% / 100.0% / 1.9s | 916 / 617 / 299 / 67.4% / 0 err / 0.6s | 612 / 280 / 8 / 320 inc / 4 to / 97.3% / 26.1s |
| qasmbench_iswap_n2 | 233 / 180 / 0 / 77.3% / 100.0% / 0.8s | 281 / 184 / 97 / 65.5% / 22 err / 0.1s | 201 / 80 / 14 / 105 inc / 2 to / 85.4% / 12.3s |
| qasmbench_linearsolver_n3 | 819 / 714 / 0 / 87.2% / 100.0% / 1.9s | 1083 / 918 / 165 / 84.8% / 0 err / 0.9s | 627 / 276 / 14 / 327 inc / 10 to / 95.3% / 56.3s |
| qasmbench_lpn_n5 | 479 / 379 / 0 / 79.1% / 100.0% / 1.2s | 422 / 297 / 125 / 70.4% / 0 err / 0.2s | 243 / 114 / 0 / 127 inc / 2 to / 100.0% / 12.7s |
| qasmbench_pea_n5 | 5865 / 4790 / 0 / 81.7% / 100.0% / 24.0s | 2839 / 2019 / 820 / 71.1% / 0 err / 6.8s | 2598 / 1061 / 99 / 1348 inc / 90 to / 92.1% / 474.6s |
| qasmbench_qaoa_n3 | 549 / 480 / 0 / 87.4% / 100.0% / 1.4s | 480 / 372 / 108 / 77.5% / 0 err / 0.3s | 387 / 157 / 17 / 201 inc / 12 to / 90.9% / 64.0s |
| qasmbench_qec_en_n5 | 1243 / 975 / 0 / 78.4% / 100.0% / 2.8s | 800 / 548 / 252 / 68.5% / 0 err / 0.6s | 585 / 252 / 18 / 305 inc / 10 to / 93.6% / 56.1s |
| qasmbench_qft_n4 | 1646 / 1039 / 0 / 63.1% / 100.0% / 3.8s | 1108 / 742 / 366 / 67.0% / 0 err / 1.2s | 936 / 345 / 75 / 486 inc / 30 to / 83.3% / 158.3s |
| qasmbench_qrng_n4 | 136 / 48 / 54 / 35.3% / 47.1% / 0.8s | 200 / 53 / 147 / 26.5% / 0 err / 0.1s | 84 / 36 / 4 / 44 inc / 0 to / 90.0% / 1.2s |
| qasmbench_quantumwalks_n2 | 891 / 816 / 7 / 91.6% / 99.1% / 2.7s | 1582 / 1403 / 179 / 88.7% / 90 err / 1.8s | 1065 / 453 / 31 / 554 inc / 27 to / 93.9% / 144.8s |
| qasmbench_teleportation_n3 | 275 / 221 / 0 / 80.4% / 100.0% / 0.9s | 291 / 220 / 71 / 75.6% / 0 err / 0.1s | 180 / 84 / 0 / 94 inc / 2 to / 100.0% / 12.2s |
| qasmbench_toffoli_n3 | 657 / 471 / 0 / 71.7% / 100.0% / 1.4s | 449 / 299 / 150 / 66.6% / 0 err / 0.2s | 414 / 158 / 34 / 216 inc / 6 to / 82.8% / 34.0s |
| qasmbench_variational_n4 | 2414 / 2014 / 0 / 83.4% / 100.0% / 7.3s | 1638 / 1300 / 338 / 79.4% / 0 err / 2.7s | 1398 / 578 / 50 / 726 inc / 44 to / 92.6% / 232.6s |
| qasmbench_vqe_n4 | 3141 / 2867 / 0 / 91.3% / 100.0% / 12.7s | 3458 / 3089 / 369 / 89.3% / 0 err / 8.1s | 2211 / 956 / 48 / 1150 inc / 57 to / 95.5% / 306.4s |
| qasmbench_wstate_n3 | 720 / 577 / 0 / 80.1% / 100.0% / 1.5s | 779 / 607 / 172 / 77.9% / 0 err / 0.4s | 458 / 207 / 6 / 239 inc / 6 to / 97.3% / 34.3s |

Totals over circuits where the tool produced a result: `{"muskit": {"circuits": 65, "generated": 73003, "killed": 59166, "errors": 202}, "qmutpy": {"circuits": 64, "all": 45311, "killed": 19269, "incompetent": 23585, "survived": 1448, "timeout": 1009}, "qtest": {"circuits": 65, "generated": 109827, "killed": 94312, "survived": 1785, "filtered": 13730}}`


### Muskit: circuits it cannot fully handle (measured)
- Pipeline: Muskit (Python 3.10, Qiskit 0.39.5) generates mutant scripts from `benchmarks/muskit_src/*.py`; each mutant is exported to QASM2 and judged in the qtest environment by the same test function as for qtest. Muskit itself runs no tests.
- Export errors by circuit (mutants Muskit generated but whose circuit could not be built or exported):
  - mqt_qaoa_3: 8 mutants, e.g. `SyntaxError: '(' was never closed (<string>, line 7)`
  - mqt_qaoa_4: 8 mutants, e.g. `SyntaxError: '(' was never closed (<string>, line 7)`
  - mqt_qaoa_5: 24 mutants, e.g. `SyntaxError: '(' was never closed (<string>, line 18)`
  - qasmbench_deutsch_n2: 14 mutants, e.g. `CircuitError: 'duplicate qubit arguments'`
  - qasmbench_grover_n2: 36 mutants, e.g. `CircuitError: 'duplicate qubit arguments'`
  - qasmbench_iswap_n2: 22 mutants, e.g. `CircuitError: 'duplicate qubit arguments'`
  - qasmbench_quantumwalks_n2: 90 mutants, e.g. `CircuitError: 'duplicate qubit arguments'`
- All other circuits in the subset ran to completion. Muskit does not filter equivalent or duplicate mutants (no filtering stage), so its generated counts include them.

### QMutPy: circuits it cannot fully handle (measured)
- Pipeline: QMutPy (MutPy fork 0.6.1, Python 3.8, Qiskit 1.2.4) mutates `build()` in `benchmarks/tool_src/*.py` with only the quantum operators QGD, QGI, QGR, QMD, QMI; the unit test calls the same benchmark test function. 900 s hard timeout per circuit.
- Failed circuits: mqt_grover_5 (failed: timeout after 900 s).
- "incompetent" mutants (not scored, counted separately): reproduced cause for QMI: the generated helper calls `ClassicalRegister`, which is not imported in the target module (standalone NameError reproduced). The cause of incompetent QGI mutants was inspected (helper functions are generated after `build()`) but not diagnosed. Totals are in the comparison table.
- QMutPy "score" is MutPy's: (killed + timeout) / (all - incompetent).
- Not run on Bugs4Q pairs or on circuits above 5 qubits / 400 gates (time budget); "same circuits where possible" is therefore limited to the subset above.

## Failures log
| item | what failed | error | attempts | final status |
|---|---|---|---|---|
| qtest filter on circuits with barriers | `AttributeError: 'NoneType' object has no attribute 'num_qubits'` (qft_n4, simon_n6, multiply_n13, qf21_n15, qpe_n9) | failure of the filter of this earlier build on instructions without a definition | 1) default run (failed); 2) removed barriers from the frozen circuits (no-ops) and re-ran (worked); 3) not needed | run with barrier-free circuits |
| qtest OOM | `--estimate` killed by kernel (rc -9, 14 GB RSS): MQT grover_7/8/10/12, QASMBench dnn_n8, basis_trotter_n4 | memory blow-up during mutant generation/filtering for circuits of roughly 600 to 1000+ gates | 1) concurrent with another run (killed, `results/raw/attempt1_oom/`); 2) re-run alone (killed again); 3) `--estimate --no-filter` under a 11 GB `ulimit -v` for grover_7 (aborted, allocation failure) | failed (no score) |
| qtest estimate too slow | `multiplier_n15` estimate phase exceeded 30 min | mutant generation + filtering time | 1) raised estimate timeout 600 s to 1800 s; no further alternatives within rule 2 | skipped |
| qtest skipped by rule 2 | `ae_12` (32 min), `qram_n20` (32 min), `ghz_state_n23` (44 min) | estimate above 30 min | none (rule) | skipped: estimate X min |
| QASMBench load errors | hhl_n10, hhl_n14, vqe_uccsd_n4/6/8: `qasm2.load`: "'q' is not defined in this scope" | Qiskit qasm2 parser rejects these files | 1) `qasm2.load` with LEGACY_CUSTOM_INSTRUCTIONS (failed); other conversions not tried (time) | failed, not run |
| QASMBench huge | factor247_n15 (660,573 gates), vqe_n24 (2,306,096 gates) | transpile/mutation infeasible | first attempt to convert one hung the generator for 30+ CPU-minutes, so a 20,000-gate guard was added | skipped, no estimate |
| QASMBench `gcm_n13` | no `.qasm` file in directory | - | - | out of scope |
| QASMBench unitary-only | bb84_n8, inverseqft_n4, ipea_n2, qec_sm_n5, shor_n5, bwt_n21, cc_n12, seca_n11, square_root_n18 | reset / classical control / mid-circuit measurement; qtest accepts only unitary circuits | none (by design) | incompatible |
| QASMBench no test written | dnn_n16, qec9xz_n17, qf21_n15, qft_n18 (>14 qubits, no analytic property, golden state too large to store) | no meaningful test could be written | - | not run |
| Bugs4Q | 35 incompatible, 2 excluded after port | see triage table | - | logged |
| QMutPy | mqt_grover_5 timeout | 900 s hard limit | single attempt | failed |
| QuMuS | not executed | needs Java + MongoDB + Chrome + cloud credentials | read-only review | reviewed only |

## QuMuS

Repo layout: `Qumu_Back_End/` (Java, Spring-style: mutant generation, Qiskit/Quirk result analysis, DB repos), `QuMu_Front_End/` (React web UI), `Scheduler/` (Python/Flask: queues, policies, composite-circuit execution on IBM/AWS Braket, result splitting). Java 3rd-party deps and a MongoDB are required; the tool is a web-app pipeline, not a library. Nothing was executed here (needs Java, MongoDB, browser, cloud credentials), so no scores for QuMuS were measured.

## Mutation operators (`model/operators/*.java`)
Operators are classes extending `Operator`, tagged by family interface (`getFamily()`): Initialization errors, Missing gate, Wrong gate, Bridging faults, Entanglement. Files present (30): `ChangeInitialValue`, `FirstGateDuplication`, `FurtherGateDuplication` (+abstract `GateDuplication`), `OneQubitGateRemoval`, `MultiQubitGateRemoval`, `ControlGateRemoval`, `SwapControlAndControlledQubits`, `SwapGatesOperator`-based gate replacements `HX HY HZ XH XY XZ YX YZ ZH ZX ZY` (each only replaces one named gate by another: H/X/Y/Z), `ForceEntanglement`, `ForceUnentanglement`, `EntanglementCorruption`, `WrongEntanglementInitialization`. README says 18 operators (UI selects). Key points:
- Circuit model is Quirk-style columns (`QColumn`) with a fixed gate set (I, X, Y, Z, H, S, Sdg, RX, RY, U, R, Swap, controlled/anti-controlled gates, user-defined gates), not Qiskit gates. Replacement operators only cover X/Y/Z/H pairs; no angle mutation operators were found in `operators/`.
- Removal is replacement by `GateNoOperation`; duplication inserts a copy of the column.
- `ChangeInitialValue` flips initial qubit values (mutates the input state, not a gate); a UI option generates mutants for all 2^n input states.
- Entanglement operators are pattern-based (look for H next to controlled-X columns and swap column order).
- Mutants are stored in MongoDB; Qiskit code is generated per mutant (`getRawQiskitCode`).

## Killed / survived decision
Two paths:
1. Hardware/simulator counts (`http/QiskitController.java`): `SimpleFitnesser.calculate` = total variation distance between original and mutant counts (sum |f_orig - f_mut| / (2*shots), only over outcomes that appear in the ORIGINAL; outcomes that only the mutant produces are not counted). Mutant is killed if `error > pValue`, where `pValue` is a user-supplied threshold (the name is a misnomer: it is a TVD threshold, not a statistical p-value). With "all inputs", the mutant is run on all 2^n basis inputs and is killed when any input exceeds the threshold (mode `OA` stops at first kill).
2. Exact amplitudes from Quirk (`ResultsController.checkKilling`, via headless Chrome scraping the Quirk export): killed if any amplitude differs in absolute real/imaginary part (`|r|` or `|i|` differs) or the vector length differs; "injured" if only signs differ (phase-only change). Exact float comparison `!=` with no tolerance.
- Score: MS = killed / total mutants (all generated mutants, no equivalence filtering found); IS = injured / total.
- No test function/assertions from the developer are used: the oracle is always "output distribution (or amplitudes) of mutant vs. original on chosen inputs".

## Hardware scheduler (`Scheduler/`)
- Mutant circuits (as URLs/Qiskit code with qubit count, shots, user, name) are put in per-provider queues (`ibm`, `aws`), each with a `ResettableTimer`; when the timer fires (or a policy condition is met) a policy packs queued circuits into ONE composite circuit whose qubit count is <= device max qubits (`create_circuit`: circuits are placed side by side on disjoint qubits), executed on IBM Quantum or AWS Braket in a thread (`executeCircuit`).
- Policies: `time` (FIFO fill by qubit budget, fixed 10000 shots), `shots` / `shots_optimized` (group circuits by most common shot count, reduce remaining shots of partially served circuits), `depth`, `shots_depth` (similar depth). README calls the default AL-FIFO.
- Unscheduler (`divideResults.py`): composite-circuit counts are marginalised per sub-circuit and re-split to each user's shot count by `proportionalAllocation` (round of probability*shots) or `stratifiedSampling` (numpy multinomial draw); results are accumulated in MongoDB. Reported claim: 92.2% mean execution-time and >90% cost reduction (README; not reproduced here).
- Caveat visible in code: parallel composition ignores crosstalk between co-scheduled circuits; noise effect is judged only through the threshold.

## Concrete differences from qtest
| Aspect | QuMuS | qtest |
|---|---|---|
| Interface | web app + Java backend + MongoDB + Flask scheduler | pytest plugin, Python only |
| Circuit model | Quirk columns (own gate set), Qiskit code generated | Qiskit `QuantumCircuit` objects |
| Oracle | compare mutant output vs original (TVD threshold on counts, or exact amplitudes); no user test | runs developer's own pytest test on every mutant |
| Kill criterion | TVD > user threshold (any input state if "all inputs") / amplitude mismatch | test raises (assertion or any error); noisy oracle uses Hellinger fidelity after ideal check |
| Operators | ~18 specific operators (X/Y/Z/H swaps, removal, duplication, control/target swap, init-value flips, entanglement patterns) | 7 generic operators over 25-gate registry (delete, replace, insert, param negate/perturb, qubit swap, control flip) incl. rotation angles |
| Equivalent-mutant handling | none found; score = killed/total | filters duplicates, equivalent, global-phase, input-masked; reports raw and effective scores, diagnoses survivors |
| Hardware | core feature: packs many mutants into one composite circuit, queue policies, unscheduler | `--backend` oracle submits ideal-killable mutants as one batch job; no composite packing |
| Scalability | exact simulation not required; limited by device qubits | statevector based, ~24 qubit limit, sampling/estimate options |

