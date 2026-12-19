import unittest
from bench import common
from bench.circuits_src.ghz import build


class T(unittest.TestCase):
    def test_ghz_operator_strong(self):
        common.check_operator("ghz", "strong", build())
