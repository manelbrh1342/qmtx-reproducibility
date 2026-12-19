import unittest
from as_tests.test_ghz_structural_exact import test_ghz_structural_exact as STRUCT_TEST
from bench.circuits_src.ghz import build


class T(unittest.TestCase):
    def test_ghz_structural_exact(self):
        STRUCT_TEST(build())
