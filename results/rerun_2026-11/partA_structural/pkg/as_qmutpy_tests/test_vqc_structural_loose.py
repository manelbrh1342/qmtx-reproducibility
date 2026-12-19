import unittest
from as_tests.test_vqc_structural_loose import test_vqc_structural_loose as STRUCT_TEST
from bench.circuits_src.vqc import build


class T(unittest.TestCase):
    def test_vqc_structural_loose(self):
        STRUCT_TEST(build())
