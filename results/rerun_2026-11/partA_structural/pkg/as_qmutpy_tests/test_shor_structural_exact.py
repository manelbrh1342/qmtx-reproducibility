import unittest
from as_tests.test_shor_structural_exact import test_shor_structural_exact as STRUCT_TEST
from bench.circuits_src.shor import build


class T(unittest.TestCase):
    def test_shor_structural_exact(self):
        STRUCT_TEST(build())
