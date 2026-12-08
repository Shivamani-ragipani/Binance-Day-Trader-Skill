#!/usr/bin/env python3
"""Alerts checked on candle closes, not ticks — wicks are noise.

Config (JSON): [{"symbol": "BTCUSDT", "interval": "1h", "level": 100000,
"direction": "above", "note": "breakout trigger"},
{"symbol": "BTCUSDT", "funding_abs_pct": 0.05, "note": "crowding"}]
Run it on a schedule (cron) at candle closes: 15m/1h/4h.
Educational tool, not financial advice.
"""
import argparse, json, sys
from pathlib import Path
for _p in (Path(__file__).resolve().parent.parent, Path(__file__).resolve().parent.parent.parent):
    if (_p / "shared").is_dir():
        sys.path.insert(0, str(_p)); break
from shared.binance_client import BinanceClient, BinanceError, parse_klines, closed_klines

EXAMPLE = [{"symbol": "BTCUSDT", "interval": "1h", "level": 100000, "direction": "above",
            "note": "example only — replace with your trigger level"}]


def check(client, alert):
    symbol = alert["symbol"].upper()
    if "funding_abs_pct" in alert:
        rate = float(client.futures_premium_index(symbol)["lastFundingRate"]) * 100
        fired = abs(rate) >= float(alert["funding_abs_pct"])
        return {"symbol": symbol, "kind": "funding", "funding_pct_8h": round(rate, 4),
                "threshold_abs_pct": alert["funding_abs_pct"], "fired": fired,
                "note": alert.get("note", "")}
    interval = alert.get("interval", "1h")
    klines = closed_klines(parse_klines(client.spot_klines(symbol, interval, limit=5)))
    close, level = klines[-1]["close"], float(alert["level"])
    direction = alert.get("direction", "above")
    fired = close > level if direction == "above" else close < level
    distance_pct = (close - level) / level * 100
    return {"symbol": symbol, "kind": "price_close", "interval": interval,
            "last_close": close, "level": level, "direction": direction,
            "distance_pct": round(distance_pct, 3), "fired": fired,
            "armed": abs(distance_pct) <= 0.5 and not fired,
            "note": alert.get("note", "")}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default="trader/alerts.json")
    ap.add_argument("--example", action="store_true", help="print an example config and exit")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if args.example:
        print(json.dumps(EXAMPLE, indent=2)); return 0
    path = Path(args.config)
    if not path.exists():
        print(f"No config at {path}. Create one (see --example) with your trigger levels.")
        return 1
    alerts = json.loads(path.read_text())
    client = BinanceClient()
    results = []
    for alert in alerts:
        try:
            results.append(check(client, alert))
        except (BinanceError, KeyError, ValueError) as e:
            results.append({"symbol": alert.get("symbol"), "error": str(e), "fired": False})
    if args.json:
        print(json.dumps(results, indent=2))
    else:
        for r in results:
            if "error" in r:
                print(f"{r['symbol']}: ERROR {r['error']}")
            elif r["kind"] == "funding":
                print(f"{r['symbol']} funding {r['funding_pct_8h']:+.4f}%/8h "
                      f"(threshold ±{r['threshold_abs_pct']}%) — {'FIRED' if r['fired'] else 'quiet'} {r['note']}")
            else:
                state = "FIRED" if r["fired"] else ("ARMED (within 0.5%)" if r["armed"] else "quiet")
                print(f"{r['symbol']} {r['interval']} close {r['last_close']:.6g} vs level {r['level']:.6g} "
                      f"({r['distance_pct']:+.2f}%) — {state} {r['note']}")
    return 0 if any(r.get("fired") for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
