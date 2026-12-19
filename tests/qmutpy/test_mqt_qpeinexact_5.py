import unittest
from tests.benchmarks.test_mqt_qpeinexact_5 import test_mqt_qpeinexact_5 as BENCH_TEST
from benchmarks.tool_src.mqt_qpeinexact_5 import build


class T(unittest.TestCase):
    def test_property(self):
        BENCH_TEST(build())
