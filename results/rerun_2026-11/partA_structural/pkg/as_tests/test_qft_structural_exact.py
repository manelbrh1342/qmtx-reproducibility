import pytest
from bench.circuits_src.qft import build


@pytest.fixture
def qc_qft():
    return build()


@pytest.mark.quantum_mutate(circuit="qc_qft")
def test_qft_structural_exact(qc_qft):
    expected = [
        ('h', [0], []),
        ('cp', [1, 0], [1.5707963267948966]),
        ('cp', [2, 0], [0.7853981633974483]),
        ('h', [1], []),
        ('cp', [2, 1], [1.5707963267948966]),
        ('h', [2], []),
        ('swap', [0, 2], []),
    ]
    actual = [(inst.operation.name, [int(qc_qft.find_bit(q).index) for q in inst.qubits], [float(p) for p in inst.operation.params])
              for inst in qc_qft.data]
    assert len(actual) == len(expected)
    for (a_name, a_qubits, a_params), (e_name, e_qubits, e_params) in zip(actual, expected):
        assert a_name == e_name
        assert a_qubits == e_qubits
        assert len(a_params) == len(e_params)
        for a, e in zip(a_params, e_params):
            assert abs(a - e) <= 1e-9
