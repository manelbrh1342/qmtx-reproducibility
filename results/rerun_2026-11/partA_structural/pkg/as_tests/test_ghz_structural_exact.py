import pytest
from bench.circuits_src.ghz import build


@pytest.fixture
def qc_ghz():
    return build()


@pytest.mark.quantum_mutate(circuit="qc_ghz")
def test_ghz_structural_exact(qc_ghz):
    expected = [
        ('h', [0], []),
        ('cx', [0, 1], []),
        ('cx', [1, 2], []),
    ]
    actual = [(inst.operation.name, [int(qc_ghz.find_bit(q).index) for q in inst.qubits], [float(p) for p in inst.operation.params])
              for inst in qc_ghz.data]
    assert len(actual) == len(expected)
    for (a_name, a_qubits, a_params), (e_name, e_qubits, e_params) in zip(actual, expected):
        assert a_name == e_name
        assert a_qubits == e_qubits
        assert len(a_params) == len(e_params)
        for a, e in zip(a_params, e_params):
            assert abs(a - e) <= 1e-9
