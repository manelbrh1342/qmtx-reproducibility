import pytest
from bench.circuits_src.dj import build


@pytest.fixture
def qc_dj():
    return build()


@pytest.mark.quantum_mutate(circuit="qc_dj")
def test_dj_structural_loose(qc_dj):
    assert qc_dj.num_qubits == 3
    assert dict(qc_dj.count_ops()) == {'h': 5, 'x': 1, 'cx': 1}
    assert qc_dj.depth() == 4
