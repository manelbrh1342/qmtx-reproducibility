import unittest
from as_tests.test_bell_structural_exact import test_bell_structural_exact as STRUCT_TEST
from bench.circuits_src.bell import build


class T(unittest.TestCase):
    def test_bell_structural_exact(self):
        STRUCT_TEST(build())
