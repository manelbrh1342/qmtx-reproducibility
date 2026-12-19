import pytest
from bench import common
from bench.circuits_src.param import build


@pytest.fixture
def qc_param():
    return build()


@pytest.mark.quantum_mutate(circuit="qc_param")
def test_param_strong(qc_param):
    common.check("param", "strong", qc_param)
