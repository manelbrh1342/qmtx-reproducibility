import pytest
from bench.circuits_src.bell import build


@pytest.fixture
def qc_bell():
    return build()


@pytest.mark.quantum_mutate(circuit="qc_bell")
def test_bell_structural_exact(qc_bell):
    expected = [
        ('h', [0], []),
        ('cx', [0, 1], []),
    ]
    actual = [(inst.operation.name, [int(qc_bell.find_bit(q).index) for q in inst.qubits], [float(p) for p in inst.operation.params])
              for inst in qc_bell.data]
    assert len(actual) == len(expected)
    for (a_name, a_qubits, a_params), (e_name, e_qubits, e_params) in zip(actual, expected):
        assert a_name == e_name
        assert a_qubits == e_qubits
        assert len(a_params) == len(e_params)
        for a, e in zip(a_params, e_params):
            assert abs(a - e) <= 1e-9
