from qiskit import QuantumRegister, ClassicalRegister, QuantumCircuit

q = QuantumRegister(3, "q")
qc = QuantumCircuit(q)
qc.h(q[0])
qc.rzz(3.141592653589793, q[2], q[1])
qc.h(q[1])
qc.h(q[2])
