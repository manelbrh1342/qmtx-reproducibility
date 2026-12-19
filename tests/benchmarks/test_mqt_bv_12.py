# Bernstein-Vazirani: output is one deterministic basis state (hidden string read off the CZ partners, ancilla |1>); probability 1 on it.
import pytest
from tests.benchmarks._common import *
import numpy as np
from qiskit.quantum_info import Statevector


@pytest.fixture
def circ():
    return load("mqt/bv_12")


@pytest.mark.quantum_mutate(circuit="circ")
def test_mqt_bv_12(circ):
    czs = [(2, 0), (4, 0), (6, 0), (8, 0), (10, 0)]
    anc = 0
    secret = sum(1 << (a if b == anc else b) for a, b in czs)
    expected = secret | (1 << anc)
    p = Statevector(circ).probabilities()
    assert p[expected] > 1 - 1e-9
