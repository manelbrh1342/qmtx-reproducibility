# Bell state Psi+ = (|01>+|10>)/sqrt2 is what the circuit should produce from the fixed input label '10' (the buggy label '01' yields Phi- instead); the bug is in the input state, not the circuit.
import pytest
import numpy as np
from qiskit.quantum_info import Statevector
from tests.benchmarks._bugs4q import build


@pytest.fixture
def circ():
    return build("b43", "fixed")


@pytest.mark.quantum_mutate(circuit="circ")
def test_bugs4q_b43(circ):
    sv = Statevector(circ).data
    ref = np.zeros(4, dtype=complex); ref[1] = ref[2] = 1 / np.sqrt(2)
    assert abs(abs(np.vdot(ref, sv)) ** 2 - 1) < 1e-9
