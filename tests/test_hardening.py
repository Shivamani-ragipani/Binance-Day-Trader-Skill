"""Regression tests for the 1.1.0 production-hardening pass."""
import os, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
for skill in ("trader-risk", "trader-exit", "trader-broker", "trader-alerts", "trader-timemachine"):
    sys.path.insert(0, str(ROOT / "skills" / skill))
from shared.binance_client import load_dotenv, format_decimal
from risk import evaluate
from exit import plan
from broker import oco_params, algo_params
from alerts import validate
from timemachine import backtest
sys.path.insert(0, str(ROOT / "skills" / "trader-scanner"))
from scan import is_excluded, is_stable_like


class TestEnvAndFormatting(unittest.TestCase):
    def test_dotenv_loads_without_overriding(self):
        with tempfile.TemporaryDirectory() as d:
            env_file = Path(d) / ".env"
            env_file.write_text("# comment\nBINANCE_ENV=mainnet\nNEW_KEY_XYZ=abc123\n")
            os.environ["BINANCE_ENV"] = "testnet"
            try:
                loaded = load_dotenv([str(env_file)])
                self.assertEqual(os.environ["BINANCE_ENV"], "testnet")  # real env wins
                self.assertEqual(os.environ["NEW_KEY_XYZ"], "abc123")
                self.assertIn("NEW_KEY_XYZ", loaded)
            finally:
                del os.environ["BINANCE_ENV"], os.environ["NEW_KEY_XYZ"]

    def test_format_decimal_no_scientific(self):
        self.assertEqual(format_decimal(0.00001), "0.00001")
        self.assertEqual(format_decimal(47556.0), "47556")
        self.assertEqual(format_decimal(0.001), "0.001")


class TestValidationRefusals(unittest.TestCase):
    def test_wrong_side_target_refused(self):
        r = evaluate(1000, 1, 100, 95, target=90, direction="long")
        self.assertTrue(any("not a target" in x for x in r["refusals"]))

    def test_leverage_bounds(self):
        with self.assertRaises(ValueError):
            evaluate(1000, 1, 100, 95, leverage=0)
        with self.assertRaises(ValueError):
            evaluate(1000, 1, 100, 95, leverage=200)

    def test_exit_tp_ordering(self):
        with self.assertRaises(ValueError):
            plan(100, 95, tp1_r=2.5, tp2_r=1.5)

    def test_alert_validation(self):
        with self.assertRaises(ValueError):
            validate({"symbol": "BTCUSDT"})  # missing level
        with self.assertRaises(ValueError):
            validate({"symbol": "BTCUSDT", "level": -5})
        self.assertEqual(validate({"symbol": "BTCUSDT", "level": 100})["level"], 100)


class TestBrokerParams(unittest.TestCase):
    def test_oco_sell_legs(self):
        p = oco_params("BTCUSDT", "SELL", 0.001, 110, 95, 94)
        self.assertEqual(p["aboveType"], "TAKE_PROFIT_LIMIT")
        self.assertEqual(p["belowType"], "STOP_LOSS_LIMIT")
        self.assertEqual(p["belowStopPrice"], 95)

    def test_oco_buy_legs_swap(self):
        p = oco_params("BTCUSDT", "BUY", 0.001, 90, 105, 106)
        self.assertEqual(p["aboveType"], "STOP_LOSS_LIMIT")
        self.assertEqual(p["belowType"], "TAKE_PROFIT_LIMIT")

    def test_oco_wrong_levels_refused(self):
        with self.assertRaises(ValueError):
            oco_params("BTCUSDT", "SELL", 0.001, 90, 95, 94)

    def test_algo_params_use_trigger_price(self):
        p = algo_params("BTCUSDT", "SELL", "STOP_MARKET", 0.001, 95)
        self.assertEqual(p["algoType"], "CONDITIONAL")
        self.assertEqual(p["triggerPrice"], 95)
        self.assertNotIn("stopPrice", p)
        self.assertEqual(p["reduceOnly"], "true")


class TestShortBacktest(unittest.TestCase):
    def test_short_direction_trades_in_downtrend(self):
        closes = [200 - i * 0.5 + (3 if i % 10 == 9 else 0) for i in range(300)]
        klines = [{"open_time": i * 3600000, "open": c, "high": c * 1.01,
                   "low": c * 0.99, "close": c, "volume": 1000,
                   "close_time": i * 3600000 + 3599999,
                   "quote_volume": 100000, "trades": 100}
                  for i, c in enumerate(closes)]
        trades = backtest(klines, "ema_pullback", direction="short")
        for t in trades:
            self.assertEqual(t["direction"], "short")
            self.assertGreater(t["stop"], t["entry"])


class TestStablecoinFilter(unittest.TestCase):
    def test_rlusd_excluded(self):
        self.assertTrue(is_excluded("RLUSDUSDT"))

    def test_unknown_stable_like_caught(self):
        self.assertTrue(is_stable_like("NEWUSDUSDT", 1.0006, -0.01))
        self.assertFalse(is_stable_like("BTCUSDT", 47614, -1.4))


if __name__ == "__main__":
    unittest.main()


sys.path.insert(0, str(ROOT / "skills" / "trader-smartmoney"))
from smartmoney import evaluate as sm_evaluate, summarise


class TestSmartMoneyFilter(unittest.TestCase):
    NOW = 1_800_000_000_000

    def _sig(self, **kw):
        base = {"ticker": "TEST", "direction": "buy", "status": "active",
                "smartMoneyCount": 5, "exitRate": 20,
                "signalTriggerTime": self.NOW - 10 * 60000,
                "alertPrice": "1.0", "currentPrice": "1.1", "maxGain": "0.2",
                "tokenTag": {}, "contractAddress": "0xabc"}
        base.update(kw)
        return base

    def test_clean_active_signal_passes(self):
        ok, reasons = sm_evaluate(self._sig(), now_ms=self.NOW)
        self.assertTrue(ok, reasons)

    def test_exited_signal_rejected(self):
        ok, reasons = sm_evaluate(self._sig(status="exitRate", exitRate=100), now_ms=self.NOW)
        self.assertFalse(ok)
        self.assertTrue(any("exitRate" in r for r in reasons))

    def test_danger_tags_rejected(self):
        sig = self._sig(tokenTag={"Token Fee": [{"tagName": "High Tax Token"}]})
        ok, reasons = sm_evaluate(sig, now_ms=self.NOW)
        self.assertFalse(ok)
        self.assertTrue(any("danger tags" in r for r in reasons))

    def test_stale_and_thin_rejected(self):
        sig = self._sig(smartMoneyCount=1,
                        signalTriggerTime=self.NOW - 500 * 60000)
        ok, reasons = sm_evaluate(sig, now_ms=self.NOW)
        self.assertFalse(ok)
        self.assertEqual(len(reasons), 2)

    def test_spot_cross_check_routes(self):
        liquid = summarise(self._sig(), {"TESTUSDT": 50_000_000}, now_ms=self.NOW)
        self.assertTrue(liquid["spot_listed"])
        self.assertIn("scanner candidate", liquid["route"])
        dex_only = summarise(self._sig(), {}, now_ms=self.NOW)
        self.assertFalse(dex_only["spot_listed"])
        self.assertIn("DEX-only", dex_only["route"])
