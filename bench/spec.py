"""Single source of truth for every benchmark circuit.

A circuit is a list of (gate, params, qubits). Python 3.8 compatible (QMutPy env).
Shor (mod 15) is special: it uses custom controlled gates and is written by hand.
"""
import math

PI = math.pi


def _ghz(n):
    ops = [("h", (), (0,))]
    for i in range(n - 1):
        ops.append(("cx", (), (i, i + 1)))
    return n, ops


def _qft(n):
    ops = []
    for i in range(n):
        ops.append(("h", (), (i,)))
        for j in range(i + 1, n):
            ops.append(("cp", (PI / 2 ** (j - i),), (j, i)))
    for k in range(n // 2):
        ops.append(("swap", (), (k, n - 1 - k)))
    return n, ops


SMALL = {
    "bell": (2, [("h", (), (0,)), ("cx", (), (0, 1))]),
    "qrng": (3, [("h", (), (0,)), ("h", (), (1,)), ("h", (), (2,))]),
    "ghz": _ghz(3),
    "dj": (3, [("x", (), (2,)), ("h", (), (0,)), ("h", (), (1,)), ("h", (), (2,)),
               ("cx", (), (0, 2)), ("h", (), (0,)), ("h", (), (1,))]),
    "grover": (2, [("h", (), (0,)), ("h", (), (1,)), ("cz", (), (0, 1)),
                   ("h", (), (0,)), ("h", (), (1,)), ("x", (), (0,)), ("x", (), (1,)),
                   ("cz", (), (0, 1)), ("x", (), (0,)), ("x", (), (1,)),
                   ("h", (), (0,)), ("h", (), (1,))]),
    "qft": _qft(3),
    "param": (1, [("h", (), (0,)), ("rz", (PI / 2,), (0,))]),
    "vqc": (4, [("ry", (0.5,), (0,)), ("ry", (1.0,), (1,)), ("ry", (1.5,), (2,)), ("ry", (2.0,), (3,)),
                ("rz", (0.3,), (0,)), ("rz", (0.6,), (1,)), ("rz", (0.9,), (2,)), ("rz", (1.2,), (3,)),
                ("cx", (), (0, 1)), ("cx", (), (1, 2)), ("cx", (), (2, 3))]),
}
SMALL_ORDER = ["bell", "qrng", "ghz", "dj", "grover", "qft", "param", "vqc", "shor"]
CIRCUITS = {}
CIRCUITS.update(SMALL)


def family(name):
    return name


def n_qubits(name):
    return 8 if name == "shor" else CIRCUITS[name][0]
