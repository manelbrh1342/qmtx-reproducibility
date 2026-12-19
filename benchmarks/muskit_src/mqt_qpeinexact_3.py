from qiskit import QuantumRegister, ClassicalRegister, QuantumCircuit

q = QuantumRegister(3, 'q')
qc = QuantumCircuit(q)
qc.h(q[0])
qc.h(q[1])
qc.x(q[2])
qc.cp(2.356194490192345, q[2], q[0])
qc.cp(-1.5707963267948966, q[2], q[1])
qc.swap(q[0], q[1])
qc.h(q[0])
qc.cp(-1.5707963267948966, q[1], q[0])
qc.h(q[1])
