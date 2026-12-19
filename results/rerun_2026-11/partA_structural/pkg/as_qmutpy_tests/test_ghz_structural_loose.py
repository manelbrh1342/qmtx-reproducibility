import unittest
from as_tests.test_ghz_structural_loose import test_ghz_structural_loose as STRUCT_TEST
from bench.circuits_src.ghz import build


class T(unittest.TestCase):
    def test_ghz_structural_loose(self):
        STRUCT_TEST(build())
