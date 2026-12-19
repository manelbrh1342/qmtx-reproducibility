# Grover search for the all-ones item: P(marked) equals sin^2((2k+1)asin(1/sqrt(N))) for the textbook iteration count k, and the flag qubit ends |1>.
import pytest
from tests.benchmarks._common import *
import numpy as np
from qiskit.quantum_info import Statevector


@pytest.fixture
def circ():
    return load("mqt/grover_6")


@pytest.mark.quantum_mutate(circuit="circ")
def test_mqt_grover_6(circ):
    sv = Statevector(circ)
    p = float(np.sin(9 * np.arcsin(1 / np.sqrt(32)))) ** 2
    pm = sv.probabilities(qargs=list(range(5)))[31]
    assert abs(pm - p) < 1e-6
    assert sv.probabilities(qargs=[5])[1] > 1 - 1e-9
