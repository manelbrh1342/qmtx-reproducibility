import unittest
from bench import common
from bench.circuits_src.qrng import build


class T(unittest.TestCase):
    def test_qrng_weak(self):
        common.check("qrng", "weak", build())
