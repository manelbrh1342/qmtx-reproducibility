from qiskit import QuantumCircuit


def build():
    qc = QuantumCircuit(3)
    qc.x(0)
    qc.h(1)
    qc.h(1)
    qc.h(2)
    qc.cz(2, 0)
    qc.h(2)
    return qc
