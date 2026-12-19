# H(0), X(1), CX(0,1) gives the Bell-type state (|01>+|10>)/sqrt2: only two outcomes at 50% each (the SO question complained about 25% on all four).
import pytest
import numpy as np
from qiskit.quantum_info import Statevector
from tests.benchmarks._bugs4q import build


@pytest.fixture
def circ():
    return build("b24", "fixed")


@pytest.mark.quantum_mutate(circuit="circ")
def test_bugs4q_b24(circ):
    sv = Statevector(circ).data
    ref = np.zeros(4, dtype=complex); ref[1] = ref[2] = 1 / np.sqrt(2)
    assert abs(abs(np.vdot(ref, sv)) ** 2 - 1) < 1e-9
