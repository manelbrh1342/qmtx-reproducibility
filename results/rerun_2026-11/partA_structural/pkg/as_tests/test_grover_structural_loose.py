import pytest
from bench.circuits_src.grover import build


@pytest.fixture
def qc_grover():
    return build()


@pytest.mark.quantum_mutate(circuit="qc_grover")
def test_grover_structural_loose(qc_grover):
    assert qc_grover.num_qubits == 2
    assert dict(qc_grover.count_ops()) == {'h': 6, 'x': 4, 'cz': 2}
    assert qc_grover.depth() == 7
