import numpy as np
import pytest
from qiskit.quantum_info import Operator
from bench import common
from bench.circuits_src.bell import build


@pytest.fixture
def qc_bell():
    return build()


@pytest.mark.quantum_mutate(circuit="qc_bell")
def test_bell_operator_weak(qc_bell):
    got, ref = Operator(qc_bell), Operator(common.build_ref("bell"))
    assert got.dim == ref.dim
    assert np.allclose(np.abs(got.data), np.abs(ref.data), atol=1e-9)
