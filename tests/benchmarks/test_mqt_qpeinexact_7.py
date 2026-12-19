# Inexact QPE: the two phase estimates adjacent to the true phase hold >= 8/pi^2 of the probability and the best one >= 4/pi^2 (textbook bound); eigenstate stays |1>.
import pytest
from tests.benchmarks._common import *
import numpy as np
from qiskit.quantum_info import Statevector


@pytest.fixture
def circ():
    return load("mqt/qpeinexact_7")


@pytest.mark.quantum_mutate(circuit="circ")
def test_mqt_qpeinexact_7(circ):
    sv = Statevector(circ)
    pc = np.sort(sv.probabilities(qargs=list(range(6))))[::-1]
    assert pc[0] >= 4 / np.pi ** 2 - 1e-9
    assert pc[0] + pc[1] >= 8 / np.pi ** 2 - 1e-9
    assert sv.probabilities(qargs=[6])[1] > 1 - 1e-9
