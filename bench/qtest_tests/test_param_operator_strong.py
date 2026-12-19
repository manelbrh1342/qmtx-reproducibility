import numpy as np
import pytest
from qiskit.quantum_info import Operator
from bench import common
from bench.circuits_src.param import build


@pytest.fixture
def qc_param():
    return build()


@pytest.mark.quantum_mutate(circuit="qc_param")
def test_param_operator_strong(qc_param):
    got, ref = Operator(qc_param), Operator(common.build_ref("param"))
    assert got.dim == ref.dim
    assert got.equiv(ref)
