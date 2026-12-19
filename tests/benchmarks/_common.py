"""Shared helpers for benchmark tests (loading frozen circuits, comparing states)."""
import os
import numpy as np
from qiskit import qasm3
from qiskit.quantum_info import Statevector

HERE = os.path.dirname(os.path.abspath(__file__))
CIRCUITS = os.path.join(os.path.dirname(HERE), "..", "benchmarks", "circuits")
GOLDEN = os.path.join(HERE, "golden")


def load(rel):
    """Load a frozen circuit (QASM3) from benchmarks/circuits/<rel>.qasm."""
    return qasm3.load(os.path.join(CIRCUITS, rel + ".qasm"))


def golden_state(name):
    return np.load(os.path.join(GOLDEN, name + ".npy"))


def fidelity_with(qc, ref):
    """|<ref|psi>|^2 for the circuit's output state (global-phase insensitive)."""
    return abs(np.vdot(ref, Statevector(qc).data)) ** 2
