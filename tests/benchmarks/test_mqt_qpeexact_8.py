# Exact QPE: the phase-bit register is one deterministic basis state (the phase integer theta drawn by MQT's seeded generator) and the eigenstate qubit stays |1>.
import pytest
from tests.benchmarks._common import *
import numpy as np
from qiskit.quantum_info import Statevector


@pytest.fixture
def circ():
    return load("mqt/qpeexact_8")


@pytest.mark.quantum_mutate(circuit="circ")
def test_mqt_qpeexact_8(circ):
    theta = 73
    sv = Statevector(circ)
    pc = sv.probabilities(qargs=list(range(7)))
    assert pc[theta] > 1 - 1e-9
    assert sv.probabilities(qargs=[7])[1] > 1 - 1e-9
