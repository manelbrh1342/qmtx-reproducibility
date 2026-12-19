import unittest
from bench import common
from bench.circuits_src.vqc import build


class T(unittest.TestCase):
    def test_vqc_strong(self):
        common.check("vqc", "strong", build())
