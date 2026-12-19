from qiskit import QuantumCircuit


def build():
    qc = QuantumCircuit(4)
    qc.h(0)
    qc.x(0)
    qc.h(1)
    qc.x(1)
    qc.h(2)
    qc.x(3)
    qc.h(3)
    qc.cx(0, 3)
    qc.x(0)
    qc.h(0)
    qc.cx(1, 3)
    qc.x(1)
    qc.h(1)
    qc.cx(2, 3)
    qc.h(2)
    return qc
