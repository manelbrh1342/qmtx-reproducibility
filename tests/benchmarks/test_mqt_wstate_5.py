# W state: equal weight 1/n on each one-hot basis state with the same sign, zero on every other state.
import pytest
from tests.benchmarks._common import *
import numpy as np
from qiskit.quantum_info import Statevector


@pytest.fixture
def circ():
    return load("mqt/wstate_5")


@pytest.mark.quantum_mutate(circuit="circ")
def test_mqt_wstate_5(circ):
    sv = Statevector(circ).data
    onehot = [1 << i for i in range(5)]
    for i in onehot:
        assert abs(abs(sv[i]) ** 2 - 1 / 5) < 1e-9
        assert abs(sv[i] - sv[onehot[0]]) < 1e-9
    assert sum(abs(sv[j]) ** 2 for j in range(32) if j not in onehot) < 1e-9
