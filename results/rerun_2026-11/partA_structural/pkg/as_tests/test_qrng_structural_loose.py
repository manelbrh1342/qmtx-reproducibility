import pytest
from bench.circuits_src.qrng import build


@pytest.fixture
def qc_qrng():
    return build()


@pytest.mark.quantum_mutate(circuit="qc_qrng")
def test_qrng_structural_loose(qc_qrng):
    assert qc_qrng.num_qubits == 3
    assert dict(qc_qrng.count_ops()) == {'h': 3}
    assert qc_qrng.depth() == 1
