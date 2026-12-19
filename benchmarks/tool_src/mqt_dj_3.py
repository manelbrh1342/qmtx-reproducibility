from qiskit import QuantumCircuit


def build():
    qc = QuantumCircuit(3)
    qc.h(0)
    qc.x(0)
    qc.h(1)
    qc.x(1)
    qc.x(2)
    qc.h(2)
    qc.cx(0, 2)
    qc.x(0)
    qc.h(0)
    qc.cx(1, 2)
    qc.x(1)
    qc.h(1)
    return qc
