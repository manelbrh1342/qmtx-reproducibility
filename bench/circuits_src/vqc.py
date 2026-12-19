from qiskit import QuantumCircuit


def build():
    qc = QuantumCircuit(4)
    qc.ry(0.5, 0)
    qc.ry(1.0, 1)
    qc.ry(1.5, 2)
    qc.ry(2.0, 3)
    qc.rz(0.3, 0)
    qc.rz(0.6, 1)
    qc.rz(0.9, 2)
    qc.rz(1.2, 3)
    qc.cx(0, 1)
    qc.cx(1, 2)
    qc.cx(2, 3)
    return qc
