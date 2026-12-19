import unittest
from as_tests.test_qrng_structural_exact import test_qrng_structural_exact as STRUCT_TEST
from bench.circuits_src.qrng import build


class T(unittest.TestCase):
    def test_qrng_structural_exact(self):
        STRUCT_TEST(build())
