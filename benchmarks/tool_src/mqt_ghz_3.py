from qiskit import QuantumCircuit


def build():
    qc = QuantumCircuit(3)
    qc.h(2)
    qc.cx(2, 1)
    qc.cx(1, 0)
    return qc
