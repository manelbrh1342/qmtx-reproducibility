# Grover search for the all-ones item: P(marked) equals sin^2((2k+1)asin(1/sqrt(N))) for the textbook iteration count k, and the flag qubit ends |1>.
import pytest
from tests.benchmarks._common import *
import numpy as np
from qiskit.quantum_info import Statevector


@pytest.fixture
def circ():
    return load("mqt/grover_4")


@pytest.mark.quantum_mutate(circuit="circ")
def test_mqt_grover_4(circ):
    sv = Statevector(circ)
    p = float(np.sin(5 * np.arcsin(1 / np.sqrt(8)))) ** 2
    pm = sv.probabilities(qargs=list(range(3)))[7]
    assert abs(pm - p) < 1e-6
    assert sv.probabilities(qargs=[3])[1] > 1 - 1e-9
