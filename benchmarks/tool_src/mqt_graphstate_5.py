from qiskit import QuantumCircuit


def build():
    qc = QuantumCircuit(5)
    qc.h(0)
    qc.h(1)
    qc.cz(0, 1)
    qc.h(2)
    qc.cz(0, 2)
    qc.h(3)
    qc.cz(1, 3)
    qc.h(4)
    qc.cz(2, 4)
    qc.cz(3, 4)
    return qc
