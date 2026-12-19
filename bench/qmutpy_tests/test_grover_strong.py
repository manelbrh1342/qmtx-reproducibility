import unittest
from bench import common
from bench.circuits_src.grover import build


class T(unittest.TestCase):
    def test_grover_strong(self):
        common.check("grover", "strong", build())
