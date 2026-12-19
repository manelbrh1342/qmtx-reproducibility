from qiskit import QuantumCircuit


def build():
    qc = QuantumCircuit(4)
    qc.h(3)
    qc.cx(3, 2)
    qc.cx(2, 1)
    qc.cx(1, 0)
    return qc
