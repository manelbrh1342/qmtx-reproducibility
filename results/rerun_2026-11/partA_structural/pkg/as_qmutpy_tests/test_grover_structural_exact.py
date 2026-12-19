import unittest
from as_tests.test_grover_structural_exact import test_grover_structural_exact as STRUCT_TEST
from bench.circuits_src.grover import build


class T(unittest.TestCase):
    def test_grover_structural_exact(self):
        STRUCT_TEST(build())
