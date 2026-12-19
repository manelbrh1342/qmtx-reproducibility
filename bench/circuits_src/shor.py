from qiskit import QuantumCircuit
from qiskit.circuit.library import QFT
from circuits.shor_helpers import c_amod15


def build():
    n_count = 4
    n_work = 4
    qc = QuantumCircuit(n_count + n_work)
    qc.h(range(n_count))
    qc.x(n_count)
    a = 7
    for i in range(n_count):
        exponent = 2 ** i
        qc.append(c_amod15(a, exponent), [i, n_count+0, n_count+1, n_count+2, n_count+3])
    qft_inv = QFT(n_count, inverse=True).to_gate()
    qc.append(qft_inv, range(n_count))
    return qc
