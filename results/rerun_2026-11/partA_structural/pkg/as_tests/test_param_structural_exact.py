import pytest
from bench.circuits_src.param import build


@pytest.fixture
def qc_param():
    return build()


@pytest.mark.quantum_mutate(circuit="qc_param")
def test_param_structural_exact(qc_param):
    expected = [
        ('h', [0], []),
        ('rz', [0], [1.5707963267948966]),
    ]
    actual = [(inst.operation.name, [int(qc_param.find_bit(q).index) for q in inst.qubits], [float(p) for p in inst.operation.params])
              for inst in qc_param.data]
    assert len(actual) == len(expected)
    for (a_name, a_qubits, a_params), (e_name, e_qubits, e_params) in zip(actual, expected):
        assert a_name == e_name
        assert a_qubits == e_qubits
        assert len(a_params) == len(e_params)
        for a, e in zip(a_params, e_params):
            assert abs(a - e) <= 1e-9
