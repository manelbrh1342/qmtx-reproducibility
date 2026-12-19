from qiskit import QuantumRegister, ClassicalRegister, QuantumCircuit

q = QuantumRegister(3, "q")
qc = QuantumCircuit(q)
qc.h(q[0])
qc.cswap(q[2], q[0], q[1])
qc.h(q[1])
qc.h(q[2])
