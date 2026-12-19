import sys, os
from pathlib import Path
from Muskit import functionalities
ROOT = Path(sys.argv[1]); out = Path(sys.argv[2]); rep = sys.argv[3]
for c in ["bell", "qrng", "ghz", "dj", "grover", "qft", "param", "shor", "vqc"]:
    d = out / rep / c; d.mkdir(parents=True, exist_ok=True)
    functionalities.createMutants(maxNum=9999999, operators=("Add", "Remove", "Replace"), types=("OneQubit", "ManyQubit"),
        gateIDs=(1,), locationIDs=(1,), originPath=str(ROOT / "bench" / "muskit_src" / (c + ".py")), savePath=str(d), all=True,
        phases=[0.0, 1.5707963267948966, 3.141592653589793, 4.71238898038469])
    print(c, sum(1 for _ in d.rglob("*.py")), flush=True)
