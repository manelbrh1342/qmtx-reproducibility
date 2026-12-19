# Experiments chapter (working draft)

## Setup

Muskit and QMutPy run on older environments: Muskit on Python 3.10 with Qiskit 0.39.5 and QMutPy on Python 3.8 with Qiskit 1.2.4, and both Python versions are out of support (3.8 since October 2024, 3.10 since October 2026).

## X.1 Mutants: quantity and quality

**Question.** For the same circuit and the same developer test, how many mutants does each tool produce, how many of them are usable, how many are actually run, and what do the tests do with them?

**Results.**

| tool | generated | invalid | filtered as harmless | executed |
| --- | --- | --- | --- | --- |
| qtest | 2044 | 0 (none reported) | 435 | 1609 |
| Muskit | 2000 | 57 | 0 | 1943 |
| QMutPy | 1157 | 622 | 0 | 535 |

Invalid: a generated mutant that never received a verdict (a Muskit build error, or a QMutPy mutant classed as incompetent).
Filtered as harmless: a mutant that qtest removes before running it
None reported: qtest builds its mutants from a fixed gate registry, so it reports no invalid mutants

| test | tool | killed | score |
| --- | --- | --- | --- |
| strong | qtest | 1609 | 100.0% |
| strong | Muskit | 1340 | 69.0% |
| strong | QMutPy | 499 | 93.3% |
| weak | qtest | 393 | 24.4% |
| weak | Muskit | 294 | 15.1% |
| weak | QMutPy | 202 | 37.8% |

Note: QMutPy also generates malformed mutants (for example a rotation angle passed as a qubit), and some of its kills come from these.

Structural tests, same circuits: loose checks the qubit count, gate counts and depth, and exact checks the full gate list.

| test | tool | generated | invalid | filtered as harmless | executed | killed | score |
| --- | --- | --- | --- | --- | --- | --- | --- |
| loose | qtest | 2044 | 0 (none reported) | 39 | 2005 | 1968 | 98.2% |
| loose | Muskit | 1693 | 57 | 0 | 1636 | 1636 | 100.0% |
| loose | QMutPy | 1157 | 622 | 0 | 535 | 535 | 100.0% |
| exact | qtest | 2044 | 0 (none reported) | 39 | 2005 | 2005 | 100.0% |
| exact | Muskit | 1693 | 57 | 0 | 1636 | 1636 | 100.0% |
| exact | QMutPy | 1157 | 622 | 0 | 535 | 535 | 100.0% |

qtest runs structural tests with only the duplicate filter, so it filters 39 mutants instead of 435.
The 37 survivors of qtest on the loose test are all operators Muskit and QMutPy dont have, so loose and exact give them the same 100%.
Muskit: not run on Shor. Its mutants are judged after a QASM export and reload, which renames Shor's custom gates, so both tests fail on the unmutated circuit. Its rows cover 8 circuits.

<!-- Sources: results/rerun_2026-11/RERUN_9CIRCUITS.md and partA/<tool>/<circuit>_{strong,weak}.txt; totals are sums over the 9 circuits. QCRMut is left out of this section. -->

## X.2 Time

**Question.** On the same circuits and with the same developer test, how long does each tool take, and how much of that is spent per mutant?

**Results.**

| tool | total, strong (s) | total, weak (s) | per generated mutant, strong (ms) | per generated mutant, weak (ms) |
| --- | --- | --- | --- | --- |
| qtest | 15.5 | 15.7 | 7.6 | 7.7 |
| Muskit | 48.7 | 45.2 | 24.4 | 22.6 |
| QMutPy | 26.3 | 26.0 | 22.7 | 22.5 |

Time: whole-process wall clock, median of 3 runs, same machine. It includes about one second of process start-up.
Muskit: Muskit does not run tests itself, so we added the test execution with our own script. Generation and the developer's test therefore run as two separate commands in two Python environments, so its time includes process start-up twice.

## X.3 Limitations

qtest handles unitary circuits only, and above 16 qubits it does not build statevectors, so mutants masked by the input state are run and reported as undetermined. The 9 circuits are small: only Shor has more than 4 qubits. Noise and hardware were not evaluated.

## X.4 Tools not compared

| tool | reason for exclusion |
| --- | --- |
| QCRMut | It judges mutants with its own chi-square test and not with the developer's test, so its scores cannot be compared. As released it crashes on all four 3-qubit circuits of our set. |
| Quantum Mutant Planner | It is a planner and not a mutation testing tool: the caller declares each mutant, and it runs one expectation check instead of the developer's tests. It handles ideal unitary circuits only. |
| TBE | It filters surviving mutants by transpiling and comparing QASM. It neither generates mutants nor runs tests. |
| QuMuS | A web application (Java back end, MongoDB, Quirk-style circuit model) that decides killed or survived by a distance between output counts, not by the developer's test. We read its code but could not run it. |
| QuanForge | It targets quantum neural networks in PennyLane and kills mutants by accuracy on a dataset, not with a developer's test on a Qiskit circuit. |
| QUMUG | 	It generates only mutants that survive its own test suite, so its pool is biased toward survivors. |

## X.5 Threats to validity

qtest is our own tool and we wrote the tests, including the strong test, so the detection results depend on them. Muskit's mutants are judged by our own script, and its kill counts vary between repetitions; we report the first. The mutant pools and denominators differ between tools, so scores are not ranked. Times are single-machine medians that include start-up, and the circuits are small (8 qubits at most).



# Experiments chapter, Part B: benchmarks (working draft)

## Setup

Two benchmark suites are used: MQT Bench for standard algorithm circuits and Bugs4Q for real faults. The same older environments apply as in Part A.

Test types: analytic means the test asserts a property derived from the algorithm. GOLDEN means the test compares against a result recorded from the unmutated circuit.

## Y.1 Mutants: quantity and quality (MQT Bench, 3 to 5 qubits)

**Question.** On MQT Bench circuits of 3 to 5 qubits, with the same developer test judging every tool's mutants, how many mutants does each tool produce, how many are run, and how many are killed?

| test type | tool | generated | invalid | filtered as harmless | executed | killed | score |
| --- | --- | --- | --- | --- | --- | --- | --- |
| analytic | qtest | 22919 | 0 (none reported) | 4353 | 18566 | 17027 | 91.7% |
| analytic | Muskit | 12981 | 0 | 0 | 12981 | 9181 | 70.7% |
| analytic | QMutPy | 10866 | 5826 | 0 | 5040 | 4650 | 92.3% |
| GOLDEN | qtest | 23955 | 0 (none reported) | 2517 | 21438 | 21438 | 100.0% |
| GOLDEN | Muskit | 19138 | 40 | 0 | 19098 | 16367 | 85.7% |
| GOLDEN | QMutPy | 13461 | 7347 | 0 | 6114 | 5800 | 94.9% |

Scores are not pooled across test types.
QMutPy: killed includes mutants that timed out, as in MutPy, and some of its kills come from malformed mutants.

## Y.2 Time (MQT Bench, 3 to 5 qubits)

**Results.**

| test type | tool | total (s) | per generated mutant (ms) |
| --- | --- | --- | --- |
| analytic | qtest | 134.8 | 5.9 |
| analytic | Muskit | 257.2 | 19.8 |
| analytic | QMutPy | 340.9 | 31.4 |
| GOLDEN | qtest | 133.4 | 5.6 |
| GOLDEN | Muskit | 334.4 | 17.5 |
| GOLDEN | QMutPy | 629.2 | 46.7 |


## Y.3 Time with circuit width (QFT, 6, 8 and 12 qubits)

**Question.** How do the three tools behave on the same circuit as it grows?

**Results.** One run per cell, strictly sequential, 900 s cap per run. No run reached the cap.

| circuit | qubits | tool | generated | invalid | filtered as harmless | executed | killed | time (s) | per generated mutant (ms) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| mqt_qft_6 | 6 | qtest | 2031 | 0 (none reported) | 919 | 1112 | 1112 | 6.3 | 3.1 |
| mqt_qft_6 | 6 | Muskit | 372 | 0 | 0 | 372 | 212 | 12.1 | 32.5 |
| mqt_qft_6 | 6 | QMutPy | 552 | 291 | 0 | 261 | 228 | 15.3 | 27.7 |
| mqt_qft_8 | 8 | qtest | 4908 | 0 (none reported) | 2330 | 2578 | 2578 | 15.2 | 3.1 |
| mqt_qft_8 | 8 | Muskit | 496 | 0 | 0 | 496 | 295 | 15.0 | 30.2 |
| mqt_qft_8 | 8 | QMutPy | 920 | 484 | 0 | 436 | 385 | 27.5 | 29.9 |
| mqt_qft_12 | 12 | qtest | 18714 | 0 (none reported) | 9395 | 9319 | 9319 | 67.9 | 3.6 |
| mqt_qft_12 | 12 | Muskit | 744 | 0 | 0 | 744 | 436 | 26.4 | 35.5 |
| mqt_qft_12 | 12 | QMutPy | 1932 | 1014 | 0 | 918 | 819 | 114.8 | 59.4 |

The pools differ strongly: at 12 qubits qtest generates 18714 mutants and Muskit 744, so total times are not comparable on their own; the per-mutant column is the fair figure.


## Y.4 Real faults (Bugs4Q)

**Question.** On the six ported Bugs4Q pairs, with the same developer test judging every tool's mutants, how many mutants does each tool produce, run and kill?

**Results.** Six of the 43 Qiskit pairs of Bugs4Q could be ported. Counts are summed over the pairs each tool ran.

| tool | pairs | generated | invalid | filtered as harmless | executed | killed | score |
| --- | --- | --- | --- | --- | --- | --- | --- |
| qtest | 6 | 1511 | 0 (none reported) | 464 | 1047 | 777 | 74.2% |
| Muskit | 5 | 1120 | 20 | 0 | 1100 | 541 | 49.2% |
| QMutPy | 6 | 797 | 424 | 0 | 373 | 294 | 78.8% |

Muskit: no result on b08, where its generation was stopped at the 900 s cap, so its row covers 5 pairs.
qtest has survivors only on b40, where it kills 93 of 363 executed mutants.

## Y.5 Not compared

Tools: the tools left out are listed in X.4.

Test types:

| test type | reason for exclusion |
| --- | --- |
| Weak tests | Part A already compares weak and strong tests on the standard circuits. |
| Sampling tests | The benchmark circuits are unitary, so the exact statevector is available and a test on counts would only add noise. |
| Structural tests | Done in Part A. |
| Metamorphic tests | They need a separate relation for each circuit family. |

Benchmarks:

| benchmark | reason for exclusion |
| --- | --- |
| QASMBench | It ships no expected outputs, and many of its circuits are unusable by qtest: 9 contain reset, classical control or mid-circuit measurement, and 2 have over 600,000 gates. |
| SupermarQ | It targets hardware performance. |
| VeriQBench | It provides circuits as OpenQASM files for verification tasks such as equivalence checking, with no tests or expected outputs. |
| Bugs4Q (37 of its 43 Qiskit pairs) | 35 are not circuit faults (API, backend or transpiler behaviour, plotting, drawing, non-unitary operations) and 2 have no specification consistent with the fixed script. |

## Y.6 Limitations

Muskit and QMutPy ran on circuits of 3 to 5 qubits, plus QFT at 6, 8 and 12 qubits; wider circuits ran with qtest only. Bugs4Q gives only 6 usable pairs: b08 and b23 (qubit order), b24 (Bell-type state), b25 (QFT), b40 (CX/CCX network) and b43 (input-state label). The evidence for b08 and b25 is weak.

## Y.7 Threats to validity

The analytic tests were written by us, so the detection results depend on them. GOLDEN tests (12 of the 41 circuits) record the expected result from the unmutated circuit, so a 100% score on them shows that changes are detected, not that the circuit is correct.
