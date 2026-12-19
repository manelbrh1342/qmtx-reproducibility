from qiskit import QuantumRegister, ClassicalRegister, QuantumCircuit

q = QuantumRegister(3, "q")
qc = QuantumCircuit(q)
qc.rzz(3.141592653589793, q[1], q[2])
qc.x(q[2])
qc.h(q[0])
qc.h(q[1])
qc.h(q[2])
qc.cx(q[0], q[2])
qc.h(q[0])
qc.h(q[1])
