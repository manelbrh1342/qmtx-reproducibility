# Graph state of the circuit's edge set: uniform magnitudes 1/sqrt(2^n) with sign (-1)^(number of edges whose endpoints are both 1) (checks every CZ).
import pytest
from tests.benchmarks._common import *
import numpy as np
from qiskit.quantum_info import Statevector


@pytest.fixture
def circ():
    return load("mqt/graphstate_7")


@pytest.mark.quantum_mutate(circuit="circ")
def test_mqt_graphstate_7(circ):
    edges = [(0, 1), (0, 6), (1, 6), (2, 3), (2, 4), (3, 5), (4, 5)]
    sv = Statevector(circ).data
    ref = np.array([(-1) ** sum(((x >> a) & 1) & ((x >> b) & 1) for a, b in edges) for x in range(128)]) / np.sqrt(128)
    assert abs(abs(np.vdot(ref, sv)) ** 2 - 1) < 1e-9
