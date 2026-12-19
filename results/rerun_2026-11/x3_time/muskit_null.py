"""Zero-mutant (fixed-cost) run of the Muskit harness: runs bench/run_muskit_bench.py unchanged, with Muskit's
createMutants replaced by a no-op, so the process does everything except generating and judging mutants.
Usage: python muskit_null.py <circuit> <weak|strong>"""
import os, runpy, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
from Muskit import functionalities
functionalities.createMutants = lambda **k: None
script = os.path.join(ROOT, "bench", "run_muskit_bench.py")
sys.argv = [script] + sys.argv[1:]
runpy.run_path(script, run_name="__main__")
