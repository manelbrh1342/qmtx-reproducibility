import unittest
from bench import common
from bench.circuits_src.param import build


class T(unittest.TestCase):
    def test_param_weak(self):
        common.check("param", "weak", build())
