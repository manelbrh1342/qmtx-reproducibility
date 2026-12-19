from qiskit import QuantumCircuit


def build():
    qc = QuantumCircuit(3)
    qc.ry(6.006735895579343, 0)
    qc.ry(1.304903297657757, 1)
    qc.ry(5.205272730965009, 2)
    qc.cx(1, 2)
    qc.cx(0, 1)
    qc.ry(0.9379672423735244, 0)
    qc.ry(3.2220464314480877, 1)
    qc.ry(0.8540080589393146, 2)
    qc.cx(1, 2)
    qc.cx(0, 1)
    qc.ry(4.329343885871547, 0)
    qc.ry(5.288856933750764, 1)
    qc.ry(2.6735518805676657, 2)
    qc.cx(1, 2)
    qc.cx(0, 1)
    qc.ry(6.012543404956273, 0)
    qc.ry(5.185719590928789, 1)
    qc.ry(2.125069481984559, 2)
    return qc
