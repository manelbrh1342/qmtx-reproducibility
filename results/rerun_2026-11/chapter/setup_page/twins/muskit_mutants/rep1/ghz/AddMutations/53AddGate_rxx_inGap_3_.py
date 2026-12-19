from qiskit import QuantumRegister, ClassicalRegister, QuantumCircuit

q = QuantumRegister(3, "q")
qc = QuantumCircuit(q)
qc.h(q[0])
qc.cx(q[0], q[1])
qc.rxx(1.5707963267948966,q[1], q[2])
qc.cx(q[1], q[2])
