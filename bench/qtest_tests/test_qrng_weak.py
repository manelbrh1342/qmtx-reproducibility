import pytest
from bench import common
from bench.circuits_src.qrng import build


@pytest.fixture
def qc_qrng():
    return build()


@pytest.mark.quantum_mutate(circuit="qc_qrng")
def test_qrng_weak(qc_qrng):
    common.check("qrng", "weak", qc_qrng)
