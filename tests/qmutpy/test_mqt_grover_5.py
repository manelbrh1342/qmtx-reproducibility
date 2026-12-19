import unittest
from tests.benchmarks.test_mqt_grover_5 import test_mqt_grover_5 as BENCH_TEST
from benchmarks.tool_src.mqt_grover_5 import build


class T(unittest.TestCase):
    def test_property(self):
        BENCH_TEST(build())
