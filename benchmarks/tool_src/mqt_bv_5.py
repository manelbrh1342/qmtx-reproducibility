from qiskit import QuantumCircuit


def build():
    qc = QuantumCircuit(5)
    qc.x(0)
    qc.h(1)
    qc.h(1)
    qc.h(2)
    qc.cz(2, 0)
    qc.h(2)
    qc.h(3)
    qc.h(3)
    qc.h(4)
    qc.cz(4, 0)
    qc.h(4)
    return qc
