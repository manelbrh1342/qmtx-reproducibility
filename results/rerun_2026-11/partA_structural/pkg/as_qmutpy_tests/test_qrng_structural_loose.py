import unittest
from as_tests.test_qrng_structural_loose import test_qrng_structural_loose as STRUCT_TEST
from bench.circuits_src.qrng import build


class T(unittest.TestCase):
    def test_qrng_structural_loose(self):
        STRUCT_TEST(build())
