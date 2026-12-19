from qiskit import QuantumCircuit


def build():
    qc = QuantumCircuit(5)
    qc.h(4)
    qc.cx(4, 3)
    qc.cx(3, 2)
    qc.cx(2, 1)
    qc.cx(1, 0)
    return qc
