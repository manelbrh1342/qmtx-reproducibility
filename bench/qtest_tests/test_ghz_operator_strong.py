import numpy as np
import pytest
from qiskit.quantum_info import Operator
from bench import common
from bench.circuits_src.ghz import build


@pytest.fixture
def qc_ghz():
    return build()


@pytest.mark.quantum_mutate(circuit="qc_ghz")
def test_ghz_operator_strong(qc_ghz):
    got, ref = Operator(qc_ghz), Operator(common.build_ref("ghz"))
    assert got.dim == ref.dim
    assert got.equiv(ref)
