# GOLDEN regression (not an independent spec): output state must equal the state of the unmutated benchmark circuit, fidelity > 1-1e-9; fixed MQT parameters (seeded).
import pytest
from tests.benchmarks._common import *
import numpy as np
from qiskit.quantum_info import Statevector


@pytest.fixture
def circ():
    return load("mqt/vqe_real_amp_10")


@pytest.mark.quantum_mutate(circuit="circ")
def test_mqt_vqe_real_amp_10(circ):
    ref = golden_state("mqt_vqe_real_amp_10")
    assert fidelity_with(circ, ref) > 1 - 1e-9
