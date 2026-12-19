from qiskit import QuantumRegister, ClassicalRegister, QuantumCircuit

q = QuantumRegister(2, "q")
qc = QuantumCircuit(q)
qc.rx(3.141592653589793,q[0])
qc.h(q[0])
qc.cx(q[0], q[1])
