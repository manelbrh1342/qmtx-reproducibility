from qiskit import QuantumRegister, ClassicalRegister, QuantumCircuit

q = QuantumRegister(2, "q")
qc = QuantumCircuit(q)
qc.cswap(q[1], q[-1], q[0])
qc.h(q[0])
qc.cx(q[0], q[1])
