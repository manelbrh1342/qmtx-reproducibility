# Reversible CX/CCX network applied to the uniform superposition (Hadamards on all 4 qubits) stays uniform: each of the 16 outcomes has probability 1/16 (buggy omits the Hadamards and only ever yields 0000).
import pytest
import numpy as np
from qiskit.quantum_info import Statevector
from tests.benchmarks._bugs4q import build


@pytest.fixture
def circ():
    return build("b40", "fixed")


@pytest.mark.quantum_mutate(circuit="circ")
def test_bugs4q_b40(circ):
    p = Statevector(circ).probabilities()
    assert np.allclose(p, 1 / 16, atol=1e-9)
