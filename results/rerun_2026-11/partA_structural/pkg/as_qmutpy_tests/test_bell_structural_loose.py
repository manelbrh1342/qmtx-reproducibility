import unittest
from as_tests.test_bell_structural_loose import test_bell_structural_loose as STRUCT_TEST
from bench.circuits_src.bell import build


class T(unittest.TestCase):
    def test_bell_structural_loose(self):
        STRUCT_TEST(build())
