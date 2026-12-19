"""Emit every tool-specific input file from bench/spec.py. Run with any Python 3."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
from bench.spec import CIRCUITS, SMALL_ORDER, n_qubits

ALL = SMALL_ORDER


def call(g, params, qs, qvar):
    args = [repr(float(p)) for p in params] + [("%s[%d]" % (qvar, q)) if qvar else str(q) for q in qs]
    return "%s.%s(%s)" % ("qc", g, ", ".join(args))


SHOR_BODY = '''from qiskit import QuantumCircuit
from qiskit.circuit.library import QFT
from circuits.shor_helpers import c_amod15


def build():
    n_count = 4
    n_work = 4
    qc = QuantumCircuit(n_count + n_work)
    qc.h(range(n_count))
    qc.x(n_count)
    a = 7
    for i in range(n_count):
        exponent = 2 ** i
        qc.append(c_amod15(a, exponent), [i, n_count+0, n_count+1, n_count+2, n_count+3])
    qft_inv = QFT(n_count, inverse=True).to_gate()
    qc.append(qft_inv, range(n_count))
    return qc
'''


def w(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="\n") as f:
        f.write(text)


for d in ("circuits_src", "qtest_tests", "qmutpy_tests", "muskit_src"):
    w(os.path.join(HERE, d, "__init__.py"), "")

for name in ALL:
    if name == "shor":
        src = SHOR_BODY
    else:
        n, ops = CIRCUITS[name]
        lines = ["from qiskit import QuantumCircuit", "", "", "def build():", "    qc = QuantumCircuit(%d)" % n]
        lines += ["    " + call(g, p, q, None) for g, p, q in ops]
        lines += ["    return qc", ""]
        src = "\n".join(lines)
    w(os.path.join(HERE, "circuits_src", name + ".py"), src)
    if name == "shor":
        msrc = ("from qiskit import QuantumRegister, QuantumCircuit\nfrom qiskit.circuit.library import QFT\n"
                "from circuits.shor_helpers import c_amod15\n\nq = QuantumRegister(8, \"q\")\nqc = QuantumCircuit(q)\n"
                "qc.h(q[0])\nqc.h(q[1])\nqc.h(q[2])\nqc.h(q[3])\nqc.x(q[4])\n"
                + "".join("qc.append(c_amod15(7, %d), [q[%d], q[4], q[5], q[6], q[7]])\n" % (2 ** i, i) for i in range(4))
                + "qc.append(QFT(4, inverse=True).to_gate(), [q[0], q[1], q[2], q[3]])\n")
    else:
        n, ops = CIRCUITS[name]
        lines = ["from qiskit import QuantumRegister, ClassicalRegister, QuantumCircuit", "",
                 "q = QuantumRegister(%d, \"q\")" % n, "qc = QuantumCircuit(q)"]
        lines += [call(g, p, qq, "q") for g, p, qq in ops]
        msrc = "\n".join(lines) + "\n"
    w(os.path.join(HERE, "muskit_src", name + ".py"), msrc)
    for kind in ("weak", "strong"):
        w(os.path.join(HERE, "qtest_tests", "test_%s_%s.py" % (name, kind)),
          'import pytest\nfrom bench import common\nfrom bench.circuits_src.%s import build\n\n\n'
          '@pytest.fixture\ndef qc_%s():\n    return build()\n\n\n'
          '@pytest.mark.quantum_mutate(circuit="qc_%s")\ndef test_%s_%s(qc_%s):\n    common.check("%s", "%s", qc_%s)\n'
          % (name, name, name, name, kind, name, name, kind, name))
        w(os.path.join(HERE, "qmutpy_tests", "test_%s_%s.py" % (name, kind)),
          'import unittest\nfrom bench import common\nfrom bench.circuits_src.%s import build\n\n\n'
          'class T(unittest.TestCase):\n    def test_%s_%s(self):\n        common.check("%s", "%s", build())\n'
          % (name, name, kind, name, kind))
print("emitted", len(ALL), "circuits")
