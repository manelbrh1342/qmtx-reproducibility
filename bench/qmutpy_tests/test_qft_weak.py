import unittest
from bench import common
from bench.circuits_src.qft import build


class T(unittest.TestCase):
    def test_qft_weak(self):
        common.check("qft", "weak", build())
