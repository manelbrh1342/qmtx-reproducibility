import unittest
from tests.benchmarks.test_mqt_qft_12 import test_mqt_qft_12 as BENCH_TEST
from tool_src.mqt_qft_12 import build


class T(unittest.TestCase):
    def test_property(self):
        BENCH_TEST(build())
