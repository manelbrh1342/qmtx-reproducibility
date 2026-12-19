import pytest
from bench import common
from bench.circuits_src.bell import build


@pytest.fixture
def qc_bell():
    return build()


@pytest.mark.quantum_mutate(circuit="qc_bell")
def test_bell_strong(qc_bell):
    common.check("bell", "strong", qc_bell)
