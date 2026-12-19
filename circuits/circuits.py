import numpy as np
from qiskit import QuantumCircuit
from qiskit.circuit import Parameter
from qiskit.circuit.library import QFT

try:
    from .shor_helpers import c_amod15
except (ImportError, ValueError):
    from shor_helpers import c_amod15


def bell_circuit():
    qc = QuantumCircuit(2)
    qc.h(0)
    qc.cx(0, 1)
    return qc


def ghz_circuit():
    qc = QuantumCircuit(3)
    qc.h(0)
    qc.cx(0, 1)
    qc.cx(1, 2)
    return qc


def dj_circuit():
    n = 2
    qc = QuantumCircuit(n + 1)
    qc.x(n)
    qc.h(range(n + 1))
    qc.cx(0, n)
    qc.h(range(n))
    return qc


def grover_circuit():
    qc = QuantumCircuit(2)
    qc.h([0, 1])
    qc.cz(0, 1)
    qc.h([0, 1])
    qc.x([0, 1])
    qc.cz(0, 1)
    qc.x([0, 1])
    qc.h([0, 1])
    return qc


def qft_circuit():
    qc = QuantumCircuit(3)
    for i in range(3):
        qc.h(i)
        for j in range(i + 1, 3):
            qc.cp(np.pi / 2 ** (j - i), j, i)
    qc.swap(0, 2)
    return qc


def param_circuit():
    theta = Parameter('theta')
    qc = QuantumCircuit(1)
    qc.h(0)
    qc.rz(theta, 0)
    return qc.assign_parameters({theta: np.pi / 2})


def shor_circuit():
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


def vqc_circuit():
    n_count = 4
    qc = QuantumCircuit(n_count)
    qc.ry(0.5, 0)
    qc.ry(1, 1)
    qc.ry(1.5, 2)
    qc.ry(2, 3)
    qc.rz(0.3, 0)
    qc.rz(0.6, 1)
    qc.rz(0.9, 2)
    qc.rz(1.2, 3)
    qc.cx(0, 1)
    qc.cx(1, 2)
    qc.cx(2, 3)
    return qc


def qrng_circuit():
    qc = QuantumCircuit(3)
    for i in range(3):
        qc.h(i)
    return qc
