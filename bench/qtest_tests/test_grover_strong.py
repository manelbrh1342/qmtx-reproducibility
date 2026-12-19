import pytest
from bench import common
from bench.circuits_src.grover import build


@pytest.fixture
def qc_grover():
    return build()


@pytest.mark.quantum_mutate(circuit="qc_grover")
def test_grover_strong(qc_grover):
    common.check("grover", "strong", qc_grover)
