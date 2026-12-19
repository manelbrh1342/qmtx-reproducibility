from qiskit import QuantumRegister, ClassicalRegister, QuantumCircuit

q = QuantumRegister(2, "q")
qc = QuantumCircuit(q)
qc.rz(0.0,q[0])
qc.cx(q[0], q[1])
