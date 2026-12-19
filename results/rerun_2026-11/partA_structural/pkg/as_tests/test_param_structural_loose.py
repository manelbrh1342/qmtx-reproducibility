import pytest
from bench.circuits_src.param import build


@pytest.fixture
def qc_param():
    return build()


@pytest.mark.quantum_mutate(circuit="qc_param")
def test_param_structural_loose(qc_param):
    assert qc_param.num_qubits == 1
    assert dict(qc_param.count_ops()) == {'h': 1, 'rz': 1}
    assert qc_param.depth() == 2
