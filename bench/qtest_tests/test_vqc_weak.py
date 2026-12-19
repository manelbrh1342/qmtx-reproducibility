import pytest
from bench import common
from bench.circuits_src.vqc import build


@pytest.fixture
def qc_vqc():
    return build()


@pytest.mark.quantum_mutate(circuit="qc_vqc")
def test_vqc_weak(qc_vqc):
    common.check("vqc", "weak", qc_vqc)
