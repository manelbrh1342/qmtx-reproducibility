import unittest
from bench import common
from bench.circuits_src.shor import build


class T(unittest.TestCase):
    def test_shor_weak(self):
        common.check("shor", "weak", build())
