import pytest
from bench import common
from bench.circuits_src.ghz import build


@pytest.fixture
def qc_ghz():
    return build()


@pytest.mark.quantum_mutate(circuit="qc_ghz")
def test_ghz_strong(qc_ghz):
    common.check("ghz", "strong", qc_ghz)
