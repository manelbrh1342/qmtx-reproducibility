import unittest
from as_tests.test_param_structural_loose import test_param_structural_loose as STRUCT_TEST
from bench.circuits_src.param import build


class T(unittest.TestCase):
    def test_param_structural_loose(self):
        STRUCT_TEST(build())
