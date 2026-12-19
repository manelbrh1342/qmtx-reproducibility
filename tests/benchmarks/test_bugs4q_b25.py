# Spec taken from the FIXED script (library-style QFT(n, inverse=True) composed in): prepared product state is mapped by the DFT matrix F[j,k]=w^(jk)/sqrt(8); NOT an independent spec (see results note).
import pytest
import numpy as np
from qiskit.quantum_info import Statevector
from qiskit import QuantumCircuit
from tests.benchmarks._bugs4q import build


@pytest.fixture
def circ():
    return build("b25", "fixed")


@pytest.mark.quantum_mutate(circuit="circ")
def test_bugs4q_b25(circ):
    n = 3
    prep = QuantumCircuit(n)
    prep.h(range(n)); prep.z(2); prep.s(1); prep.z(0); prep.t(0)
    psi = Statevector(prep).data
    w = np.exp(2j * np.pi / 8)
    F = np.array([[w ** (j * k) for k in range(8)] for j in range(8)]) / np.sqrt(8)
    assert abs(abs(np.vdot(F @ psi, Statevector(circ).data)) ** 2 - 1) < 1e-9
