# QFT of |0..0>: uniform magnitudes 1/sqrt(2^n) with identical phase (checks every Hadamard / controlled phase as far as |0> exercises them).
import pytest
from tests.benchmarks._common import *
import numpy as np
from qiskit.quantum_info import Statevector


@pytest.fixture
def circ():
    return load("mqt/qft_12")


@pytest.mark.quantum_mutate(circuit="circ")
def test_mqt_qft_12(circ):
    sv = Statevector(circ).data
    ref = np.ones(4096) / np.sqrt(4096)
    assert abs(abs(np.vdot(ref, sv)) ** 2 - 1) < 1e-9
