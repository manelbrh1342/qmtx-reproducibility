# GHZ state: amplitude 1/sqrt2 on |0..0> and |1..1> with equal sign, nothing elsewhere (checks populations and the relative phase).
import pytest
from tests.benchmarks._common import *
import numpy as np
from qiskit.quantum_info import Statevector


@pytest.fixture
def circ():
    return load("mqt/ghz_10")


@pytest.mark.quantum_mutate(circuit="circ")
def test_mqt_ghz_10(circ):
    sv = Statevector(circ).data
    assert abs(abs(sv[0]) ** 2 - 0.5) < 1e-9 and abs(abs(sv[-1]) ** 2 - 0.5) < 1e-9
    assert abs(sv[0] - sv[-1]) < 1e-9
    assert np.sum(np.abs(sv[1:-1]) ** 2) < 1e-9
