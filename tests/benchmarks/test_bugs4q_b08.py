# Controlled-RZ ladder: circuit operator equals diag with phase e^{-i(pi/4)(-1)^b1} e^{-i(pi/8)(-1)^b2} when control bit b0=1 (Bug_5 intent: control is qubit 0, targets 1 and 2); compared as an operator, not from |0>.
import pytest
import numpy as np
from qiskit.quantum_info import Statevector
from qiskit.quantum_info import Operator
from tests.benchmarks._bugs4q import build


@pytest.fixture
def circ():
    return build("b08", "fixed")


@pytest.mark.quantum_mutate(circuit="circ")
def test_bugs4q_b08(circ):
    U = Operator(circ).data
    ref = np.zeros(8, dtype=complex)
    for x in range(8):
        b0, b1, b2 = x & 1, (x >> 1) & 1, (x >> 2) & 1
        ref[x] = np.exp(-1j * (np.pi / 4) * (-1) ** b1) * np.exp(-1j * (np.pi / 8) * (-1) ** b2) if b0 else 1
    assert np.allclose(U, np.diag(ref), atol=1e-9)
