"""Ports of Bugs4Q buggy/fixed Qiskit programs to modern Qiskit 2.x circuit builders.
Only the circuit-construction code is ported (API renames: cu1->cp, iden->id, from_label state kept as in the script);
measurements, backend execution and plotting are dropped. build(pair, "buggy"|"fixed") returns the circuit.
Source programs: Bugs4Q, https://github.com/Z-928/Bugs4Q (Apache-2.0); the pairs b08, b23, b24, b25, b40 and b43 are rows of the triage table in results/BENCHMARK_RESULTS.md.
"""
import math
from math import pi
import numpy as np
from qiskit import QuantumCircuit, QuantumRegister


def b08(v):  # Terra Bug_5 (#5580): controlled-RZ qubit order
    c = QuantumCircuit(3)
    if v == "buggy":
        c.crz(pi / 2, 2, 0); c.crz(pi / 4, 2, 1)
    else:
        c.crz(pi / 2, 0, 1); c.crz(pi / 4, 0, 2)
    return c


def b23(v):  # stackoverflow-6-10 bug_1: ccx qubit order (leading reset() on fresh qubits dropped: no-op, qtest is unitary-only)
    c = QuantumCircuit(3)
    c.x(0); c.x(1)
    if v == "buggy":
        c.ccx(0, 1, 2)
    else:
        c.ccx(2, 1, 0)
    return c


def b24(v):  # stackoverflow-6-10 bug_2: H instead of X on qubit 1
    c = QuantumCircuit(2)
    c.h(0)
    c.h(1) if v == "buggy" else c.x(1)
    c.cx(0, 1)
    return c


def b25(v):  # stackoverflow-6-10 bug_3: hand-written inverse-QFT vs library-style QFT(n, inverse=True) composed in
    n = 3
    c = QuantumCircuit(n)
    c.h(range(n)); c.z(2); c.s(1); c.z(0); c.t(0)
    old = QuantumCircuit(n)
    for i in range(n // 2): old.swap(i, n - 1 - i)
    for i in range(n):
        old.h(i)
        for j in range(i + 1, n): old.cp(-pi / 2 ** (j - i), j, i)
    c.compose(old if v == "buggy" else old.inverse(), inplace=True)
    return c


def b33(v):  # StackExchange/4: Grover with oracle ((S0*S1)+(S1*!S2*S3)); buggy resets ancillas, fixed uncomputes them
    m = QuantumRegister(1); s = QuantumRegister(4); a = QuantumRegister(3)
    c = QuantumCircuit(s, m, a)   # classical register / measurement dropped; qubit order: search 0-3, m 4, anc 5-7
    c.x(m); c.h(m); c.h(s)
    for _ in range(2):
        c.x(s[2]); c.ccx(s[1], s[2], a[0]); c.ccx(s[3], a[0], a[1])
        if v == "buggy":
            c.x(s[2])
        c.ccx(s[0], s[1], a[2])
        c.x(a); c.ccx(a[1], a[2], m[0])
        if v == "buggy":
            c.x(a); c.x(m); c.reset(a)
            c.h(s); c.x(s); c.ccx(s[0], s[1], a[0]); c.ccx(s[2], a[0], a[1]); c.ccx(s[3], a[1], m[0]); c.x(s); c.x(m); c.h(s)
            c.reset(a)
        else:
            c.x(m)
            c.x(a); c.ccx(s[0], s[1], a[2]); c.ccx(s[3], a[0], a[1]); c.ccx(s[1], s[2], a[0]); c.x(s[2])
            c.h(s); c.x(s); c.ccx(s[0], s[1], a[0]); c.ccx(s[2], a[0], a[1]); c.ccx(s[3], a[1], m[0]); c.x(s); c.x(m)
            c.ccx(s[2], a[0], a[1]); c.ccx(s[0], s[1], a[0]); c.h(s)
            # trailing reset(ancillas) of the script dropped: ancillas are back in |0>, so it is a no-op (qtest is unitary-only)
    return c


def b40(v):  # StackExchange-page-1-25 Bug_9: missing Hadamards, circuit only ever sees |0000>
    c = QuantumCircuit(4)
    if v == "fixed":
        for i in range(4): c.h(i)
    c.cx(3, 1); c.cx(1, 0); c.cx(0, 1); c.ccx(3, 2, 1); c.cx(1, 2); c.cx(3, 2)
    return c


def b43(v):  # StackExchange_2 bug_2: initial state label '01' (buggy) vs '10' (fixed); returns the evolved state circuit
    c = QuantumCircuit(2)
    for i, ch in enumerate(reversed("01" if v == "buggy" else "10")):
        if ch == "1": c.x(i)
    c.h(0); c.cx(0, 1)
    return c


BUILDERS = dict(b08=b08, b23=b23, b24=b24, b25=b25, b33=b33, b40=b40, b43=b43)


def build(pair, v):
    return BUILDERS[pair](v)
