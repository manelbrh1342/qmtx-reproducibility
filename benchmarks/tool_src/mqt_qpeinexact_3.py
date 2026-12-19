from qiskit import QuantumCircuit


def build():
    qc = QuantumCircuit(3)
    qc.h(0)
    qc.h(1)
    qc.x(2)
    qc.cp(2.356194490192345, 2, 0)
    qc.cp(-1.5707963267948966, 2, 1)
    qc.swap(0, 1)
    qc.h(0)
    qc.cp(-1.5707963267948966, 1, 0)
    qc.h(1)
    return qc
