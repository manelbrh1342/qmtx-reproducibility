from qiskit import QuantumRegister, ClassicalRegister, QuantumCircuit

q = QuantumRegister(2, "q")
qc = QuantumCircuit(q)
qc.rx(4.71238898038469,q[0])
qc.h(q[0])
qc.cx(q[0], q[1])
