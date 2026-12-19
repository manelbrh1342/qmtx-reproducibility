# Graph state of the circuit's edge set: uniform magnitudes 1/sqrt(2^n) with sign (-1)^(number of edges whose endpoints are both 1) (checks every CZ).
import pytest
from tests.benchmarks._common import *
import numpy as np
from qiskit.quantum_info import Statevector


@pytest.fixture
def circ():
    return load("mqt/graphstate_10")


@pytest.mark.quantum_mutate(circuit="circ")
def test_mqt_graphstate_10(circ):
    edges = [(0, 6), (0, 7), (1, 7), (1, 9), (2, 5), (2, 8), (3, 4), (3, 5), (4, 9), (6, 8)]
    sv = Statevector(circ).data
    ref = np.array([(-1) ** sum(((x >> a) & 1) & ((x >> b) & 1) for a, b in edges) for x in range(1024)]) / np.sqrt(1024)
    assert abs(abs(np.vdot(ref, sv)) ** 2 - 1) < 1e-9
