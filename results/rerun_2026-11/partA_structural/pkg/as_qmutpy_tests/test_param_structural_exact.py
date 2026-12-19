import unittest
from as_tests.test_param_structural_exact import test_param_structural_exact as STRUCT_TEST
from bench.circuits_src.param import build


class T(unittest.TestCase):
    def test_param_structural_exact(self):
        STRUCT_TEST(build())
