import pytest
from bench.circuits_src.dj import build


@pytest.fixture
def qc_dj():
    return build()


@pytest.mark.quantum_mutate(circuit="qc_dj")
def test_dj_structural_exact(qc_dj):
    expected = [
        ('x', [2], []),
        ('h', [0], []),
        ('h', [1], []),
        ('h', [2], []),
        ('cx', [0, 2], []),
        ('h', [0], []),
        ('h', [1], []),
    ]
    actual = [(inst.operation.name, [int(qc_dj.find_bit(q).index) for q in inst.qubits], [float(p) for p in inst.operation.params])
              for inst in qc_dj.data]
    assert len(actual) == len(expected)
    for (a_name, a_qubits, a_params), (e_name, e_qubits, e_params) in zip(actual, expected):
        assert a_name == e_name
        assert a_qubits == e_qubits
        assert len(a_params) == len(e_params)
        for a, e in zip(a_params, e_params):
            assert abs(a - e) <= 1e-9
