# Exact QPE: the phase-bit register is one deterministic basis state (the phase integer theta drawn by MQT's seeded generator) and the eigenstate qubit stays |1>.
import pytest
from tests.benchmarks._common import *
import numpy as np
from qiskit.quantum_info import Statevector


@pytest.fixture
def circ():
    return load("mqt/qpeexact_10")


@pytest.mark.quantum_mutate(circuit="circ")
def test_mqt_qpeexact_10(circ):
    theta = 292
    sv = Statevector(circ)
    pc = sv.probabilities(qargs=list(range(9)))
    assert pc[theta] > 1 - 1e-9
    assert sv.probabilities(qargs=[9])[1] > 1 - 1e-9
