import unittest
from tests.benchmarks.test_mqt_qpeexact_3 import test_mqt_qpeexact_3 as BENCH_TEST
from benchmarks.tool_src.mqt_qpeexact_3 import build


class T(unittest.TestCase):
    def test_property(self):
        BENCH_TEST(build())
