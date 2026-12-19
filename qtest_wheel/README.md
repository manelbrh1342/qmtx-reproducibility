# qmtx build used for the comparison

`qtest-2.0.0-cp313-cp313-win_amd64.whl` is a compiled build of qmtx 2.0.0 for Windows 64 bit and Python 3.13. `python setup_envs.py`
installs it into `envs/qtest`, and `python reproduce.py` prints the wheel's file name and the start of its SHA-256 in the report, so a
reader can see which build produced a run.

What the wheel contains: the qmtx modules (`diagnosis`, `equivalence`, `gates`, `mutant_filter`, `mutant_types`, `mutants`, `oracle`,
`sampling`, `test_kind` and the pytest plugin implementation `_plugin_impl`) as native extension modules (`*.pyd`), an empty
`qtest/__init__.py`, and `qtest/plugin.py`, a 5-function Python file that only forwards pytest's hooks to the compiled implementation
(pluggy accepts only plain Python functions as hook implementations). The package metadata and the `pytest11` entry point are those of
qmtx 2.0.0. The source code of qmtx is not part of this package.

How it was built: from qmtx commit `12f8601757d49e3102f160e10686f6ce5a8ba5bb` (clean tree), translated to C with Cython 3.3.2 and compiled
with the clang of Zig 0.17.1 (target x86_64-windows-gnu), linked against the Python 3.13 import library.

Check of this build (19 December 2026, same machine): replay 17 of 17 pages identical; the qmtx runs of the live stage give the same
generated, filtered, executed and killed counts as the archived runs (see README, section 8). qmtx runs about twice as fast as the
interpreted source, so the times in `output/live` are not comparable with the times in the chapter.

## Licence

This build is not under the MIT licence of the rest of the package. You may download, install and run it unchanged to verify the results of the paper and publish what you find, and redistribute it unchanged as part of this package (including forks and the Zenodo record). Other uses, separate or modified redistribution, and reverse engineering beyond what the law allows are not permitted. The full text is in `LICENSE-qmtx.txt` (and inside the wheel, in `qtest-2.0.0.dist-info/licenses/LICENSE`). Contact: manel_brahimi@univ-tlemcen.dz.
