import unittest
from as_tests.test_dj_structural_loose import test_dj_structural_loose as STRUCT_TEST
from bench.circuits_src.dj import build


class T(unittest.TestCase):
    def test_dj_structural_loose(self):
        STRUCT_TEST(build())
