import pytest
from bench import common
from bench.circuits_src.shor import build


@pytest.fixture
def qc_shor():
    return build()


@pytest.mark.quantum_mutate(circuit="qc_shor")
def test_shor_strong(qc_shor):
    common.check("shor", "strong", qc_shor)
