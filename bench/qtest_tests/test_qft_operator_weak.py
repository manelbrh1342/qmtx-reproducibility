import numpy as np
import pytest
from qiskit.quantum_info import Operator
from bench import common
from bench.circuits_src.qft import build


@pytest.fixture
def qc_qft():
    return build()


@pytest.mark.quantum_mutate(circuit="qc_qft")
def test_qft_operator_weak(qc_qft):
    got, ref = Operator(qc_qft), Operator(common.build_ref("qft"))
    assert got.dim == ref.dim
    assert np.allclose(np.abs(got.data), np.abs(ref.data), atol=1e-9)
