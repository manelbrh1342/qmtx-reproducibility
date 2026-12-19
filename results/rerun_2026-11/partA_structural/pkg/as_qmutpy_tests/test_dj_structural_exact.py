import unittest
from as_tests.test_dj_structural_exact import test_dj_structural_exact as STRUCT_TEST
from bench.circuits_src.dj import build


class T(unittest.TestCase):
    def test_dj_structural_exact(self):
        STRUCT_TEST(build())
