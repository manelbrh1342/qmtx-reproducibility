import unittest
from bench import common
from bench.circuits_src.qft import build


class T(unittest.TestCase):
    def test_qft_strong(self):
        common.check("qft", "strong", build())
