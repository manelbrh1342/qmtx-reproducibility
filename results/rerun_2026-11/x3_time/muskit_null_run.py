"""Zero-mutant (fixed-cost) run of any Muskit harness script: runs the given script unchanged, with Muskit's
createMutants replaced by a no-op, so the process does everything except generating mutants (and so judges none).
Usage: python muskit_null_run.py <script.py> [script arguments...]"""
import runpy, sys
from Muskit import functionalities
functionalities.createMutants = lambda **k: None
script = sys.argv[1]
sys.argv = [script] + sys.argv[2:]
runpy.run_path(script, run_name="__main__")
