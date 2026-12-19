import unittest
from bench import common
from bench.circuits_src.ghz import build


class T(unittest.TestCase):
    def test_ghz_weak(self):
        common.check("ghz", "weak", build())
