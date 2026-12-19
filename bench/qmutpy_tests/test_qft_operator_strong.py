import unittest
from bench import common
from bench.circuits_src.qft import build


class T(unittest.TestCase):
    def test_qft_operator_strong(self):
        common.check_operator("qft", "strong", build())
