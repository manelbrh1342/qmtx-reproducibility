# Graph state of the circuit's edge set: uniform magnitudes 1/sqrt(2^n) with sign (-1)^(number of edges whose endpoints are both 1) (checks every CZ).
import pytest
from tests.benchmarks._common import *
import numpy as np
from qiskit.quantum_info import Statevector


@pytest.fixture
def circ():
    return load("mqt/graphstate_12")


@pytest.mark.quantum_mutate(circuit="circ")
def test_mqt_graphstate_12(circ):
    edges = [(0, 2), (0, 7), (1, 7), (1, 11), (2, 3), (3, 9), (4, 6), (4, 9), (5, 8), (5, 11), (6, 10), (8, 10)]
    sv = Statevector(circ).data
    ref = np.array([(-1) ** sum(((x >> a) & 1) & ((x >> b) & 1) for a, b in edges) for x in range(4096)]) / np.sqrt(4096)
    assert abs(abs(np.vdot(ref, sv)) ** 2 - 1) < 1e-9
