from qiskit import QuantumRegister, ClassicalRegister, QuantumCircuit

q = QuantumRegister(1, "q")
qc = QuantumCircuit(q)
qc.h(q[0])
qc.rxx(1.5707963267948966, q[-1],  q[0])
qc.rz(1.5707963267948966, q[0])
