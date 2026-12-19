import numpy as np
import pytest
from qiskit.quantum_info import Operator
from bench import common
from bench.circuits_src.grover import build


@pytest.fixture
def qc_grover():
    return build()


@pytest.mark.quantum_mutate(circuit="qc_grover")
def test_grover_operator_weak(qc_grover):
    got, ref = Operator(qc_grover), Operator(common.build_ref("grover"))
    assert got.dim == ref.dim
    assert np.allclose(np.abs(got.data), np.abs(ref.data), atol=1e-9)
