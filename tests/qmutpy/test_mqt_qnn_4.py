import unittest
from tests.benchmarks.test_mqt_qnn_4 import test_mqt_qnn_4 as BENCH_TEST
from benchmarks.tool_src.mqt_qnn_4 import build


class T(unittest.TestCase):
    def test_property(self):
        BENCH_TEST(build())
