# QFT of the GHZ state: amplitude[j] = (1 + w^(j(2^n-1)))/sqrt(2*2^n) with w = e^(2 pi i/2^n) (analytic DFT of the GHZ vector, checks phases).
import pytest
from tests.benchmarks._common import *
import numpy as np
from qiskit.quantum_info import Statevector


@pytest.fixture
def circ():
    return load("mqt/qftentangled_7")


@pytest.mark.quantum_mutate(circuit="circ")
def test_mqt_qftentangled_7(circ):
    sv = Statevector(circ).data
    w = np.exp(2j * np.pi / 128)
    ref = np.array([(1 + w ** (j * (128 - 1))) for j in range(128)]) / np.sqrt(2 * 128)
    assert abs(abs(np.vdot(ref, sv)) ** 2 - 1) < 1e-9
