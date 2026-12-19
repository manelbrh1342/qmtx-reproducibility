from qiskit import QuantumRegister, ClassicalRegister, QuantumCircuit

q = QuantumRegister(4, "q")
qc = QuantumCircuit(q)
qc.ry(0.5, q[0])
qc.ry(1.0, q[1])
qc.ry(1.5, q[2])
qc.ry(2.0, q[3])
qc.rz(0.3, q[0])
qc.rz(0.6, q[1])
qc.rz(0.9, q[2])
qc.rz(1.2, q[3])
qc.cx(q[0], q[1])
qc.cx(q[1], q[2])
qc.cx(q[2], q[3])

qc.rzz(1.5707963267948966,q[1],q[0])