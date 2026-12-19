import unittest
from bench import common
from bench.circuits_src.qrng import build


class T(unittest.TestCase):
    def test_qrng_operator_strong(self):
        common.check_operator("qrng", "strong", build())
