from qiskit import QuantumRegister, ClassicalRegister, QuantumCircuit

q = QuantumRegister(4, 'q')
qc = QuantumCircuit(q)
qc.h(q[3])
qc.cx(q[3], q[2])
qc.cx(q[2], q[1])
qc.cx(q[1], q[0])
