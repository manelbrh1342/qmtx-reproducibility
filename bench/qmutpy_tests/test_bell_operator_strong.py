import unittest
from bench import common
from bench.circuits_src.bell import build


class T(unittest.TestCase):
    def test_bell_operator_strong(self):
        common.check_operator("bell", "strong", build())
