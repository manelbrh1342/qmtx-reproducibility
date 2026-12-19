import unittest
from as_tests.test_shor_structural_loose import test_shor_structural_loose as STRUCT_TEST
from bench.circuits_src.shor import build


class T(unittest.TestCase):
    def test_shor_structural_loose(self):
        STRUCT_TEST(build())
