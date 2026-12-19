import unittest
from bench import common
from bench.circuits_src.qrng import build


class T(unittest.TestCase):
    def test_qrng_strong(self):
        common.check("qrng", "strong", build())
