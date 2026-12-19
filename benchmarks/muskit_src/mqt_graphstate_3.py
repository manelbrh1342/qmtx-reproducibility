from qiskit import QuantumRegister, ClassicalRegister, QuantumCircuit

q = QuantumRegister(3, 'q')
qc = QuantumCircuit(q)
qc.h(q[0])
qc.h(q[1])
qc.cz(q[0], q[1])
qc.h(q[2])
qc.cz(q[0], q[2])
qc.cz(q[1], q[2])
