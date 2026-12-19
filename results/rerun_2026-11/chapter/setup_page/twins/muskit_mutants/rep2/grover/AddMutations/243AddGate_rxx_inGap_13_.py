from qiskit import QuantumRegister, ClassicalRegister, QuantumCircuit

q = QuantumRegister(2, "q")
qc = QuantumCircuit(q)
qc.h(q[0])
qc.h(q[1])
qc.cz(q[0], q[1])
qc.h(q[0])
qc.h(q[1])
qc.x(q[0])
qc.x(q[1])
qc.cz(q[0], q[1])
qc.x(q[0])
qc.x(q[1])
qc.h(q[0])
qc.h(q[1])

qc.rxx(3.141592653589793,q[1],q[0])