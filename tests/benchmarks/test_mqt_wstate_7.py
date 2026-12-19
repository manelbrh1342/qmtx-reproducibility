# W state: equal weight 1/n on each one-hot basis state with the same sign, zero on every other state.
import pytest
from tests.benchmarks._common import *
import numpy as np
from qiskit.quantum_info import Statevector


@pytest.fixture
def circ():
    return load("mqt/wstate_7")


@pytest.mark.quantum_mutate(circuit="circ")
def test_mqt_wstate_7(circ):
    sv = Statevector(circ).data
    onehot = [1 << i for i in range(7)]
    for i in onehot:
        assert abs(abs(sv[i]) ** 2 - 1 / 7) < 1e-9
        assert abs(sv[i] - sv[onehot[0]]) < 1e-9
    assert sum(abs(sv[j]) ** 2 for j in range(128) if j not in onehot) < 1e-9
