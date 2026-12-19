from qiskit import QuantumRegister, QuantumCircuit
from qiskit.circuit.library import QFT
from circuits.shor_helpers import c_amod15

q = QuantumRegister(8, "q")
qc = QuantumCircuit(q)
qc.h(q[0])
qc.h(q[1])
qc.h(q[2])
qc.h(q[3])
qc.rzz(1.5707963267948966, q[5], q[4])
qc.x(q[4])
qc.append(c_amod15(7, 1), [q[0], q[4], q[5], q[6], q[7]])
qc.append(c_amod15(7, 2), [q[1], q[4], q[5], q[6], q[7]])
qc.append(c_amod15(7, 4), [q[2], q[4], q[5], q[6], q[7]])
qc.append(c_amod15(7, 8), [q[3], q[4], q[5], q[6], q[7]])
qc.append(QFT(4, inverse=True).to_gate(), [q[0], q[1], q[2], q[3]])
