import pytest
from bench.circuits_src.vqc import build


@pytest.fixture
def qc_vqc():
    return build()


@pytest.mark.quantum_mutate(circuit="qc_vqc")
def test_vqc_structural_exact(qc_vqc):
    expected = [
        ('ry', [0], [0.5]),
        ('ry', [1], [1.0]),
        ('ry', [2], [1.5]),
        ('ry', [3], [2.0]),
        ('rz', [0], [0.3]),
        ('rz', [1], [0.6]),
        ('rz', [2], [0.9]),
        ('rz', [3], [1.2]),
        ('cx', [0, 1], []),
        ('cx', [1, 2], []),
        ('cx', [2, 3], []),
    ]
    actual = [(inst.operation.name, [int(qc_vqc.find_bit(q).index) for q in inst.qubits], [float(p) for p in inst.operation.params])
              for inst in qc_vqc.data]
    assert len(actual) == len(expected)
    for (a_name, a_qubits, a_params), (e_name, e_qubits, e_params) in zip(actual, expected):
        assert a_name == e_name
        assert a_qubits == e_qubits
        assert len(a_params) == len(e_params)
        for a, e in zip(a_params, e_params):
            assert abs(a - e) <= 1e-9
