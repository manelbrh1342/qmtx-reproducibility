import pytest
from bench.circuits_src.shor import build


@pytest.fixture
def qc_shor():
    return build()


@pytest.mark.quantum_mutate(circuit="qc_shor")
def test_shor_structural_exact(qc_shor):
    expected = [
        ('h', [0], []),
        ('h', [1], []),
        ('h', [2], []),
        ('h', [3], []),
        ('x', [4], []),
        ('c7^1 mod 15', [0, 4, 5, 6, 7], []),
        ('c7^2 mod 15', [1, 4, 5, 6, 7], []),
        ('c7^4 mod 15', [2, 4, 5, 6, 7], []),
        ('c7^8 mod 15', [3, 4, 5, 6, 7], []),
        ('IQFT', [0, 1, 2, 3], []),
    ]
    actual = [(inst.operation.name, [int(qc_shor.find_bit(q).index) for q in inst.qubits], [float(p) for p in inst.operation.params])
              for inst in qc_shor.data]
    assert len(actual) == len(expected)
    for (a_name, a_qubits, a_params), (e_name, e_qubits, e_params) in zip(actual, expected):
        assert a_name == e_name
        assert a_qubits == e_qubits
        assert len(a_params) == len(e_params)
        for a, e in zip(a_params, e_params):
            assert abs(a - e) <= 1e-9
