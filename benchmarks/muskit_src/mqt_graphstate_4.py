from qiskit import QuantumRegister, ClassicalRegister, QuantumCircuit

q = QuantumRegister(4, 'q')
qc = QuantumCircuit(q)
qc.h(q[0])
qc.h(q[1])
qc.cz(q[0], q[1])
qc.h(q[2])
qc.cz(q[1], q[2])
qc.h(q[3])
qc.cz(q[0], q[3])
qc.cz(q[2], q[3])
