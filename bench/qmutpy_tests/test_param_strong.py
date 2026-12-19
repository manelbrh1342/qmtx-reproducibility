import unittest
from bench import common
from bench.circuits_src.param import build


class T(unittest.TestCase):
    def test_param_strong(self):
        common.check("param", "strong", build())
