from qiskit import QuantumRegister, ClassicalRegister, QuantumCircuit

q = QuantumRegister(3, 'q')
qc = QuantumCircuit(q)
qc.x(q[0])
qc.h(q[1])
qc.h(q[1])
qc.h(q[2])
qc.cz(q[2], q[0])
qc.h(q[2])
