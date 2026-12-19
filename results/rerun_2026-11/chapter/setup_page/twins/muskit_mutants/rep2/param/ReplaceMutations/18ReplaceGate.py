from qiskit import QuantumRegister, ClassicalRegister, QuantumCircuit

q = QuantumRegister(1, "q")
qc = QuantumCircuit(q)
qc.h(q[0])
qc.y( q[0])
