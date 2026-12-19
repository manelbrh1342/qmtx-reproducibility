import pytest
from bench import common
from bench.circuits_src.dj import build


@pytest.fixture
def qc_dj():
    return build()


@pytest.mark.quantum_mutate(circuit="qc_dj")
def test_dj_strong(qc_dj):
    common.check("dj", "strong", qc_dj)
