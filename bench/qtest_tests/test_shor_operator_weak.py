import numpy as np
import pytest
from qiskit.quantum_info import Operator
from bench import common
from bench.circuits_src.shor import build


@pytest.fixture
def qc_shor():
    return build()


@pytest.mark.quantum_mutate(circuit="qc_shor")
def test_shor_operator_weak(qc_shor):
    got, ref = Operator(qc_shor), Operator(common.build_ref("shor"))
    assert got.dim == ref.dim
    assert np.allclose(np.abs(got.data), np.abs(ref.data), atol=1e-9)
