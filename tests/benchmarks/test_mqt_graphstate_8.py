# Graph state of the circuit's edge set: uniform magnitudes 1/sqrt(2^n) with sign (-1)^(number of edges whose endpoints are both 1) (checks every CZ).
import pytest
from tests.benchmarks._common import *
import numpy as np
from qiskit.quantum_info import Statevector


@pytest.fixture
def circ():
    return load("mqt/graphstate_8")


@pytest.mark.quantum_mutate(circuit="circ")
def test_mqt_graphstate_8(circ):
    edges = [(0, 3), (0, 6), (1, 2), (1, 5), (2, 5), (3, 4), (4, 7), (6, 7)]
    sv = Statevector(circ).data
    ref = np.array([(-1) ** sum(((x >> a) & 1) & ((x >> b) & 1) for a, b in edges) for x in range(256)]) / np.sqrt(256)
    assert abs(abs(np.vdot(ref, sv)) ** 2 - 1) < 1e-9
