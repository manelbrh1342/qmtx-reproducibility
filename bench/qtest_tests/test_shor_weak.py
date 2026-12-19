import pytest
from bench import common
from bench.circuits_src.shor import build


@pytest.fixture
def qc_shor():
    return build()


@pytest.mark.quantum_mutate(circuit="qc_shor")
def test_shor_weak(qc_shor):
    common.check("shor", "weak", qc_shor)
