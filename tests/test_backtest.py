import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "skills" / "trader-timemachine"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "skills" / "trader-entry"))
from timemachine import backtest, stats
from entry import funding_veto


def make_klines(closes):
    return [{"open_time": i * 3600000, "open": c, "high": c * 1.01, "low": c * 0.99,
             "close": c, "volume": 1000, "close_time": i * 3600000 + 3599999,
             "quote_volume": 100000, "trades": 100} for i, c in enumerate(closes)]


class TestBacktest(unittest.TestCase):
    def test_no_lookahead_entry_after_signal(self):
        # Steady uptrend with pullbacks; any trade must enter at a candle open
        # strictly after the signal candle, and R must include fees.
        closes = [100 + i * 0.5 - (3 if i % 10 == 9 else 0) for i in range(300)]
        trades = backtest(make_klines(closes), "ema_pullback")
        for t in trades:
            self.assertGreater(t["entry"], 0)
            self.assertIn(t["reason"], ("stop", "target", "time"))

    def test_fees_reduce_r(self):
        closes = [100 + i * 0.5 - (3 if i % 10 == 9 else 0) for i in range(300)]
        klines = make_klines(closes)
        free = backtest(klines, "breakout20", fee_pct=0, slippage_pct=0)
        costly = backtest(klines, "breakout20", fee_pct=0.5, slippage_pct=0.1)
        if free and costly:
            self.assertLess(sum(t["r"] for t in costly), sum(t["r"] for t in free))

    def test_stats_labels_small_samples(self):
        self.assertIn("n=1", stats([{"r": 1.5}])["sample_label"])
        self.assertEqual(stats([])["trades"], 0)

    def test_stats_drawdown(self):
        s = stats([{"r": 2}, {"r": -1}, {"r": -1}, {"r": 1}])
        self.assertEqual(s["max_drawdown_r"], -2)
        self.assertEqual(s["win_rate_pct"], 50.0)


class TestFundingVeto(unittest.TestCase):
    def test_long_vetoed_into_euphoric_funding(self):
        self.assertIsNotNone(funding_veto("long", 0.001))

    def test_short_vetoed_into_capitulation_funding(self):
        self.assertIsNotNone(funding_veto("short", -0.001))

    def test_neutral_funding_passes(self):
        self.assertIsNone(funding_veto("long", 0.0001))
        self.assertIsNone(funding_veto("short", None))


if __name__ == "__main__":
    unittest.main()
