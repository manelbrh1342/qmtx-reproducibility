from qiskit import QuantumCircuit


def build():
    qc = QuantumCircuit(4)
    qc.h(0)
    qc.h(1)
    qc.cz(0, 1)
    qc.h(2)
    qc.cz(1, 2)
    qc.h(3)
    qc.cz(0, 3)
    qc.cz(2, 3)
    return qc
