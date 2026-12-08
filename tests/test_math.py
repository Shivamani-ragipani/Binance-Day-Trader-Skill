import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "skills" / "trader-risk"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "skills" / "trader-scanner"))
from shared.risk_math import (position_size, reward_risk, round_down_to_step,
                              liquidation_check, funding_cost, apply_fees_slippage)
from shared.indicators import ema, rsi, atr
from risk import evaluate
from scan import is_excluded


class TestSizing(unittest.TestCase):
    def test_quantity_is_risk_over_distance(self):
        r = position_size(1000, 1, entry=100, stop=95)
        self.assertAlmostEqual(r["risk_usdt"], 10)
        self.assertAlmostEqual(r["quantity"], 2.0)
        self.assertAlmostEqual(r["notional_usdt"], 200)

    def test_short_sizing(self):
        r = position_size(500, 2, entry=50, stop=55, direction="short")
        self.assertAlmostEqual(r["quantity"], 2.0)

    def test_wrong_side_stop_rejected(self):
        with self.assertRaises(ValueError):
            position_size(1000, 1, entry=100, stop=105, direction="long")

    def test_reward_risk(self):
        self.assertAlmostEqual(reward_risk(100, 95, 110), 2.0)

    def test_rr_gate_refuses(self):
        r = evaluate(1000, 1, 100, 95, target=105)
        self.assertTrue(r["refusals"])

    def test_high_risk_refused_without_override(self):
        r = evaluate(1000, 5, 100, 95, target=115)
        self.assertTrue(any("2% ceiling" in x for x in r["refusals"]))

    def test_min_notional_refuses_small_account(self):
        filters = {"step_size": 0.001, "tick_size": 0.01, "min_notional": 5.0,
                   "min_qty": 0.0, "status": "TRADING", "base": "BTC", "quote": "USDT"}
        # $7 account, 1% risk, wide stop -> notional under $5 minimum.
        r = evaluate(7, 1, 100000, 90000, target=115000, filters=filters)
        self.assertTrue(any("minNotional" in x for x in r["refusals"]))


class TestPrecisionAndLiquidation(unittest.TestCase):
    def test_round_down_step(self):
        self.assertEqual(round_down_to_step(1.2349, 0.001), 1.234)
        self.assertEqual(round_down_to_step(100.019, 0.01), 100.01)

    def test_liquidation_far_beyond_stop_ok(self):
        r = liquidation_check(entry=100, stop=95, leverage=3)
        self.assertTrue(r["ok"])
        self.assertLess(r["liquidation_price_approx"], 95)

    def test_high_leverage_liquidation_inside_stop_refused(self):
        r = liquidation_check(entry=100, stop=90, leverage=20)
        self.assertFalse(r["ok"])

    def test_funding_cost(self):
        self.assertAlmostEqual(funding_cost(1000, 0.0001, periods=3), 0.3)

    def test_fees_slippage_direction(self):
        self.assertGreater(apply_fees_slippage(100, "buy"), 100)
        self.assertLess(apply_fees_slippage(100, "sell"), 100)


class TestIndicatorsAndFilters(unittest.TestCase):
    def test_ema_seeds_and_tracks(self):
        out = ema([float(i) for i in range(1, 60)], 20)
        self.assertIsNone(out[18])
        self.assertIsNotNone(out[-1])
        self.assertLess(out[-1], 59)

    def test_rsi_bounds(self):
        closes = [100 + i for i in range(40)]
        self.assertEqual(rsi(closes)[-1], 100.0)

    def test_atr_positive(self):
        klines = [{"high": 11, "low": 9, "close": 10} for _ in range(30)]
        self.assertGreater(atr(klines)[-1], 0)

    def test_scanner_exclusions(self):
        self.assertTrue(is_excluded("USDCUSDT"))      # stablecoin pair
        self.assertTrue(is_excluded("BTCUPUSDT"))     # leveraged token
        self.assertTrue(is_excluded("ETHDOWNUSDT"))
        self.assertFalse(is_excluded("BTCUSDT"))
        self.assertFalse(is_excluded("JUPUSDT"))      # real coin ending in UP


if __name__ == "__main__":
    unittest.main()
