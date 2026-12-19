import pytest
from bench.circuits_src.shor import build


@pytest.fixture
def qc_shor():
    return build()


@pytest.mark.quantum_mutate(circuit="qc_shor")
def test_shor_structural_loose(qc_shor):
    assert qc_shor.num_qubits == 8
    assert dict(qc_shor.count_ops()) == {'h': 4, 'x': 1, 'c7^1 mod 15': 1, 'c7^2 mod 15': 1, 'c7^4 mod 15': 1, 'c7^8 mod 15': 1, 'IQFT': 1}
    assert qc_shor.depth() == 6
