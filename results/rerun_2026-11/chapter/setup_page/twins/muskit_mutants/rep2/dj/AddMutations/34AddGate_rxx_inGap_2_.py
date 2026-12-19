from qiskit import QuantumRegister, ClassicalRegister, QuantumCircuit

q = QuantumRegister(3, "q")
qc = QuantumCircuit(q)
qc.x(q[2])
qc.rxx(1.5707963267948966, q[1], q[0])
qc.h(q[0])
qc.h(q[1])
qc.h(q[2])
qc.cx(q[0], q[2])
qc.h(q[0])
qc.h(q[1])
