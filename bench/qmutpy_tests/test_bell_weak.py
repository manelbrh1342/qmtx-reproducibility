import unittest
from bench import common
from bench.circuits_src.bell import build


class T(unittest.TestCase):
    def test_bell_weak(self):
        common.check("bell", "weak", build())
