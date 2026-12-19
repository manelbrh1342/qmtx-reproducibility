from qiskit import QuantumRegister, ClassicalRegister, QuantumCircuit

q = QuantumRegister(2, "q")
qc = QuantumCircuit(q)
qc.h(q[0])
qc.rzz(1.5707963267948966,q[0], q[1])
qc.cx(q[0], q[1])
