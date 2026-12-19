import unittest
from as_tests.test_vqc_structural_exact import test_vqc_structural_exact as STRUCT_TEST
from bench.circuits_src.vqc import build


class T(unittest.TestCase):
    def test_vqc_structural_exact(self):
        STRUCT_TEST(build())
