import unittest
from bench import common
from bench.circuits_src.vqc import build


class T(unittest.TestCase):
    def test_vqc_weak(self):
        common.check("vqc", "weak", build())
