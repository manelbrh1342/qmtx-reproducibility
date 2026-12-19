import numpy as np
import pytest
from qiskit.quantum_info import Operator
from bench import common
from bench.circuits_src.dj import build


@pytest.fixture
def qc_dj():
    return build()


@pytest.mark.quantum_mutate(circuit="qc_dj")
def test_dj_operator_strong(qc_dj):
    got, ref = Operator(qc_dj), Operator(common.build_ref("dj"))
    assert got.dim == ref.dim
    assert got.equiv(ref)
