# Toffoli on |110> (q0=q1=1, q2=0) must leave the register unchanged: the script's expected output is '011' (target is q0, control q2=0 blocks the flip).
import pytest
import numpy as np
from qiskit.quantum_info import Statevector
from tests.benchmarks._bugs4q import build


@pytest.fixture
def circ():
    return build("b23", "fixed")


@pytest.mark.quantum_mutate(circuit="circ")
def test_bugs4q_b23(circ):
    p = Statevector(circ).probabilities()
    assert p[0b011] > 1 - 1e-9
