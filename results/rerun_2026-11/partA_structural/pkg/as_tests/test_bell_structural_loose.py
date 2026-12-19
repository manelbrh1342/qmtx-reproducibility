import pytest
from bench.circuits_src.bell import build


@pytest.fixture
def qc_bell():
    return build()


@pytest.mark.quantum_mutate(circuit="qc_bell")
def test_bell_structural_loose(qc_bell):
    assert qc_bell.num_qubits == 2
    assert dict(qc_bell.count_ops()) == {'h': 1, 'cx': 1}
    assert qc_bell.depth() == 2
