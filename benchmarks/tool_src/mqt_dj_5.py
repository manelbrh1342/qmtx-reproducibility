from qiskit import QuantumCircuit


def build():
    qc = QuantumCircuit(5)
    qc.h(0)
    qc.x(0)
    qc.h(1)
    qc.x(1)
    qc.h(2)
    qc.h(3)
    qc.x(4)
    qc.h(4)
    qc.cx(0, 4)
    qc.x(0)
    qc.h(0)
    qc.cx(1, 4)
    qc.x(1)
    qc.h(1)
    qc.cx(2, 4)
    qc.h(2)
    qc.cx(3, 4)
    qc.h(3)
    return qc
