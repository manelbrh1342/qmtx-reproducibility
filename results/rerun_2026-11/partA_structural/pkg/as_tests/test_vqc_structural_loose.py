import pytest
from bench.circuits_src.vqc import build


@pytest.fixture
def qc_vqc():
    return build()


@pytest.mark.quantum_mutate(circuit="qc_vqc")
def test_vqc_structural_loose(qc_vqc):
    assert qc_vqc.num_qubits == 4
    assert dict(qc_vqc.count_ops()) == {'ry': 4, 'rz': 4, 'cx': 3}
    assert qc_vqc.depth() == 5
