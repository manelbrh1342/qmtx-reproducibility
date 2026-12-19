import unittest
from as_tests.test_grover_structural_loose import test_grover_structural_loose as STRUCT_TEST
from bench.circuits_src.grover import build


class T(unittest.TestCase):
    def test_grover_structural_loose(self):
        STRUCT_TEST(build())
