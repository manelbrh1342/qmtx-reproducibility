# Deutsch-Jozsa with the balanced oracle: data register measures one deterministic string that is never all-zeros (all-zeros would mean constant).
import pytest
from tests.benchmarks._common import *
import numpy as np
from qiskit.quantum_info import Statevector


@pytest.fixture
def circ():
    return load("mqt/dj_12")


@pytest.mark.quantum_mutate(circuit="circ")
def test_mqt_dj_12(circ):
    p = Statevector(circ).probabilities(qargs=list(range(11)))
    assert p[0] < 1e-9
    assert p.max() > 1 - 1e-9
