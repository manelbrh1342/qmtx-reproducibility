from qiskit import QuantumRegister, ClassicalRegister, QuantumCircuit

q = QuantumRegister(3, 'q')
qc = QuantumCircuit(q)
qc.crz(1.5707963267948966, q[0], q[1])
qc.crz(0.7853981633974483, q[0], q[2])
