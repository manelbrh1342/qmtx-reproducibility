# Licences of this package

Copyright (c) 2026 BRAHIMI Manel, unless stated otherwise. Different parts have different
licences. The licence texts are in `LICENSES/`; `REUSE.toml` assigns a licence to every file.

1. **Code written for this package**: `reproduce.py`, `setup_envs.py`, `reproduce.bat`, `lib/`,
   `bench/`, `circuits/`, `tests/`, and the `*.py` page and analysis scripts under `results/`.
   Licence: MIT (`LICENSE`, `LICENSES/MIT.txt`). Exceptions: see 5 (the parts adapted from or
   based on third-party material).

2. **Archived raw outputs and tables** under `results/`, including the circuits that Muskit
   generated from our own circuits (`results/**/muskit_mutants/`), and `benchmarks/*.json`
   written by us. Licence: CC BY 4.0 (`LICENSES/CC-BY-4.0.txt`). This applies only to what we
   hold rights in; third-party material keeps its own licence (see 5). Please cite the paper.

3. **`inputs/full_chapter_X1_Y7.pdf`**: the text of the experimental section of the paper as it
   was before typesetting. Not under an open licence: all rights reserved
   (`LICENSES/LicenseRef-paper-all-rights-reserved.txt`). It is included only so that the replay
   stage can compare the pages it rebuilds with it.

4. **The compiled qmtx build in `qtest_wheel/`**: NOT under MIT or CC BY. Licence:
   `qtest_wheel/LICENSE-qmtx.txt` (`LicenseRef-qmtx-build`). In short: you may download, install
   and run it unchanged to reproduce, check or critique the results of the paper and publish what
   you find, and redistribute it unchanged as part of this package (including forks and copies of
   the Zenodo record). No other use, no separate or modified redistribution, no decompilation
   beyond what the law allows. The source code of qmtx is not part of this package.

5. **Third-party material** (keeps its own licence):
   - `vendor/qmutpy`: QMutPy, the MutPy fork from https://github.com/danielfobooss/mutpy at
     commit 9c902b3c71712bd17f24ddd5032669b0e10da4b4 (`vendor/qmutpy/SOURCE.txt`), included
     **unmodified**. MutPy: Copyright 2011 Konrad Halas. Apache License 2.0 (`LICENSES/Apache-2.0.txt`;
     header in `vendor/qmutpy/LICENSE`).
   - `vendor/astmonkey-0.3.6.tar.gz`: astmonkey 0.3.6 by Konrad Halas, the unmodified source
     distribution from PyPI. Licensed under Apache-2.0 according to its repository
     (https://github.com/mutpy/astmonkey) and its `setup.py`; part of its code derives from
     `codegen.py` by Armin Ronacher (2008) under a BSD licence, as stated in `astmonkey/visitors.py`
     inside the archive.
   - `benchmarks/circuits/mqt/` and the files derived from these circuits (`benchmarks/tool_src/mqt_*`,
     `benchmarks/muskit_src/mqt_*`, `tests/benchmarks/test_mqt_*`, `tests/benchmarks/golden/mqt_*`,
     `tests/qmutpy/test_mqt_*`): circuits generated with MQT Bench
     (https://github.com/munich-quantum-toolkit/bench), MIT License, Copyright (c) 2023 - 2026 Chair
     for Design Automation, Technical University of Munich, and (c) 2025 - 2026 Munich Quantum
     Software Company GmbH; generated in November 2026, version not recorded; notice in
     `benchmarks/circuits/mqt/LICENSE-MQT-Bench.txt`. Please cite Quetschlich, Burgholzer and
     Wille, Quantum 7, 1062 (2023).
   - `tests/benchmarks/_bugs4q.py`, `tests/benchmarks/test_bugs4q_*.py`: ports to current Qiskit of
     programs from Bugs4Q (https://github.com/Z-928/Bugs4Q, Apache License 2.0; retrieved in
     November 2026). Only the circuit-construction code is ported (API renames; measurement,
     execution and plotting dropped); the docstring of `_bugs4q.py` says so.
   - `benchmarks/qasmbench_meta.json`: names and sizes of circuits of QASMBench
     (https://github.com/pnnl/QASMBench, BSD-style licence, Copyright (c) 2020, Battelle Memorial
     Institute). No QASMBench circuit is included. Please cite Li et al., ACM Transactions on
     Quantum Computing, 2022, doi:10.1145/3550488.
   - `circuits/shor_helpers.py` (`c_amod15`) and its copy in `bench/circuits_src/shor.py`: adapted
     from the Shor's algorithm example of the Qiskit Textbook
     (https://github.com/Qiskit/textbook, Apache License 2.0).

6. **Not included, downloaded by `setup_envs.py` under their own licences**: Muskit (AGPL-3.0,
   Simula Research Laboratory) and the Python packages in `environments/*_requirements.txt`
   (Qiskit and others).
