from qiskit import QuantumRegister, ClassicalRegister, QuantumCircuit

q = QuantumRegister(5, 'q')
qc = QuantumCircuit(q)
qc.h(q[4])
qc.cx(q[4], q[3])
qc.cx(q[3], q[2])
qc.cx(q[2], q[1])
qc.cx(q[1], q[0])
