import unittest
from bench import common
from bench.circuits_src.vqc import build


class T(unittest.TestCase):
    def test_vqc_operator_strong(self):
        common.check_operator("vqc", "strong", build())
