from qiskit import QuantumRegister, ClassicalRegister, QuantumCircuit

q = QuantumRegister(3, 'q')
qc = QuantumCircuit(q)
qc.ry(-0.7853981633974483, q[0])
qc.ry(-0.9553166181245093, q[1])
qc.x(q[2])
qc.cz(q[2], q[1])
qc.ry(0.9553166181245093, q[1])
qc.cz(q[1], q[0])
qc.ry(0.7853981633974483, q[0])
qc.cx(q[1], q[2])
qc.cx(q[0], q[1])
