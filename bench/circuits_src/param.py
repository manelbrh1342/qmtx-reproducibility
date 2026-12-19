from qiskit import QuantumCircuit


def build():
    qc = QuantumCircuit(1)
    qc.h(0)
    qc.rz(1.5707963267948966, 0)
    return qc
