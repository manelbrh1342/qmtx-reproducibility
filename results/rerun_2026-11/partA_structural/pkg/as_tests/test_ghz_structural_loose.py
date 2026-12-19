import pytest
from bench.circuits_src.ghz import build


@pytest.fixture
def qc_ghz():
    return build()


@pytest.mark.quantum_mutate(circuit="qc_ghz")
def test_ghz_structural_loose(qc_ghz):
    assert qc_ghz.num_qubits == 3
    assert dict(qc_ghz.count_ops()) == {'cx': 2, 'h': 1}
    assert qc_ghz.depth() == 3
