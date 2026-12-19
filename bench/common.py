"""Shared builders and developer tests, identical for every tool.

weak  : probability-based (or, for small QFT/Shor, structural) check.
strong: the weak assertions plus statevector equality with an independent reference.
Python 3.8 and Qiskit 0.39 .. 2.x compatible.
"""
import functools
import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
from bench.spec import CIRCUITS, family


def build_ref(name):
    """Reference circuit built from the spec data (independent of any emitted source)."""
    if name == "shor":
        from circuits.circuits import shor_circuit
        return shor_circuit()
    n, ops = CIRCUITS[name]
    qc = QuantumCircuit(n)
    for g, params, qs in ops:
        getattr(qc, g)(*params, *qs)
    return qc


@functools.lru_cache(maxsize=None)
def ref_state(name):
    return Statevector(build_ref(name))


def _weak(name, qc):
    fam = family(name)
    if fam == "bell":
        probs = Statevector(qc).probabilities_dict()
        assert probs.get("00", 0) > 0.4
        assert probs.get("11", 0) > 0.4
        assert "01" not in probs
        assert "10" not in probs
    elif fam == "qrng":
        probs = Statevector(qc).probabilities_dict()
        assert probs.get("000", 0) < 1.0
    elif fam == "ghz":
        probs = Statevector(qc).probabilities_dict()
        assert probs.get("000", 0) > 0.4
        assert probs.get("111", 0) > 0.4
        assert "001" not in probs
        assert "010" not in probs
    elif fam == "dj":
        probs = Statevector(qc).probabilities_dict()
        assert len([k for k in probs if probs[k] > 1e-9 and k[1:] != "00"]) > 0
    elif fam == "grover":
        probs = Statevector(qc).probabilities_dict()
        assert probs.get("11", 0) > 0.4
    elif fam == "qft":
        from qiskit.quantum_info import Operator
        assert Operator(qc).is_unitary()
    elif fam == "param":
        probs = Statevector(qc).probabilities_dict()
        assert probs.get("0", 0) > 0.3
    elif fam == "vqc":
        probs = Statevector(qc).probabilities_dict()
        assert len(probs) > 1
    elif fam == "shor":
        probs = Statevector(qc).probabilities_dict(qargs=range(4))
        peak = probs.get("0000", 0) + probs.get("0100", 0) + probs.get("1000", 0) + probs.get("1100", 0)
        assert peak > 0.8
    else:
        raise ValueError(name)


def check(name, kind, qc):
    """Developer test. Raises AssertionError when the circuit is judged wrong."""
    if kind == "weak":
        _weak(name, qc)
    elif kind == "strong":
        _weak(name, qc)
        assert Statevector(qc).equiv(ref_state(name))
    else:
        raise ValueError(kind)


def check_operator(name, kind, qc):
    """Operator test (the circuit's full matrix, so every input). Raises AssertionError when the circuit is judged wrong.
    strong: the matrix equals the reference matrix up to global phase.
    weak: the magnitude of every matrix entry equals the reference's (signs and phases ignored)."""
    from qiskit.quantum_info import Operator
    got, ref = Operator(qc), Operator(build_ref(name))
    assert got.dim == ref.dim
    if kind == "strong":
        assert got.equiv(ref)
    elif kind == "weak":
        assert np.allclose(np.abs(got.data), np.abs(ref.data), atol=1e-9)
    else:
        raise ValueError(kind)
