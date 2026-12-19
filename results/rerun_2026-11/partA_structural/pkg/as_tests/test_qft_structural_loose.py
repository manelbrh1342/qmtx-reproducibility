import pytest
from bench.circuits_src.qft import build


@pytest.fixture
def qc_qft():
    return build()


@pytest.mark.quantum_mutate(circuit="qc_qft")
def test_qft_structural_loose(qc_qft):
    assert qc_qft.num_qubits == 3
    assert dict(qc_qft.count_ops()) == {'h': 3, 'cp': 3, 'swap': 1}
    assert qc_qft.depth() == 6
