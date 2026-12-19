import numpy as np
import pytest
from qiskit.quantum_info import Operator
from bench import common
from bench.circuits_src.vqc import build


@pytest.fixture
def qc_vqc():
    return build()


@pytest.mark.quantum_mutate(circuit="qc_vqc")
def test_vqc_operator_strong(qc_vqc):
    got, ref = Operator(qc_vqc), Operator(common.build_ref("vqc"))
    assert got.dim == ref.dim
    assert got.equiv(ref)
