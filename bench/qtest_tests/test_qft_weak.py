import pytest
from bench import common
from bench.circuits_src.qft import build


@pytest.fixture
def qc_qft():
    return build()


@pytest.mark.quantum_mutate(circuit="qc_qft")
def test_qft_weak(qc_qft):
    common.check("qft", "weak", qc_qft)
