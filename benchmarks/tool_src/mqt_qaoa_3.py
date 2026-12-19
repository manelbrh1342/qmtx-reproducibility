from qiskit import QuantumCircuit


def build():
    qc = QuantumCircuit(3)
    qc.h(0)
    qc.h(1)
    qc.rzz(10.410545461930019, 0, 1)
    qc.rx(12.013471791158686, 0)
    qc.h(2)
    qc.rzz(10.410545461930019, 1, 2)
    qc.rx(12.013471791158686, 1)
    qc.rzz(1.8759344847470487, 0, 1)
    qc.rx(2.609806595315514, 0)
    qc.rx(12.013471791158686, 2)
    qc.rzz(1.8759344847470487, 1, 2)
    qc.rx(2.609806595315514, 1)
    qc.rx(2.609806595315514, 2)
    return qc
