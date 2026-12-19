import unittest
from bench import common
from bench.circuits_src.dj import build


class T(unittest.TestCase):
    def test_dj_strong(self):
        common.check("dj", "strong", build())
