import numpy as np
import pytest
from qiskit.quantum_info import Operator
from bench import common
from bench.circuits_src.qrng import build


@pytest.fixture
def qc_qrng():
    return build()


@pytest.mark.quantum_mutate(circuit="qc_qrng")
def test_qrng_operator_weak(qc_qrng):
    got, ref = Operator(qc_qrng), Operator(common.build_ref("qrng"))
    assert got.dim == ref.dim
    assert np.allclose(np.abs(got.data), np.abs(ref.data), atol=1e-9)
