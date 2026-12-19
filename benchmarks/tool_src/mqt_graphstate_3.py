from qiskit import QuantumCircuit


def build():
    qc = QuantumCircuit(3)
    qc.h(0)
    qc.h(1)
    qc.cz(0, 1)
    qc.h(2)
    qc.cz(0, 2)
    qc.cz(1, 2)
    return qc
