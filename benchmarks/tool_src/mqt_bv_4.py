from qiskit import QuantumCircuit


def build():
    qc = QuantumCircuit(4)
    qc.x(0)
    qc.h(1)
    qc.h(1)
    qc.h(2)
    qc.cz(2, 0)
    qc.h(2)
    qc.h(3)
    qc.h(3)
    return qc
