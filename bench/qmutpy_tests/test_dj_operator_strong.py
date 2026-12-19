import unittest
from bench import common
from bench.circuits_src.dj import build


class T(unittest.TestCase):
    def test_dj_operator_strong(self):
        common.check_operator("dj", "strong", build())
