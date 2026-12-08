#!/usr/bin/env python3
"""Binance API integration — paper/testnet by default, mainnet by CONFIRM.

- HMAC-SHA256 signed requests, server-time sync, recvWindow.
- Default environment: Spot Testnet (testnet.binance.vision).
- Mainnet orders require BINANCE_ENV=mainnet AND --confirm CONFIRM with the
  full order printed first. One confirmation per order, never standing.
- Keys from environment variables only. Read-only first, trading second.
- WITHDRAWAL permission must never be requested, enabled or used. There is
  no withdrawal code in this repo, deliberately.
Educational tool, not financial advice.
"""
import argparse, json, os, sys
from pathlib import Path
for _p in (Path(__file__).resolve().parent.parent, Path(__file__).resolve().parent.parent.parent):
    if (_p / "shared").is_dir():
        sys.path.insert(0, str(_p)); break
from shared.binance_client import BinanceClient, BinanceError, symbol_filters
from shared.risk_math import round_down_to_step, check_min_notional


def preview_order(symbol, side, quantity, price, stop, target, risk_usdt, env, market):
    return {"environment": env, "market": market, "symbol": symbol, "side": side,
            "quantity": quantity, "price": price, "stop": stop, "target": target,
            "risk_usdt": risk_usdt,
            "warning": "REAL MONEY" if env == "mainnet" else "testnet/paper — no real funds"}


def require_confirmation(env, confirm, preview):
    print(json.dumps(preview, indent=2))
    if env == "mainnet" and confirm != "CONFIRM":
        raise BinanceError("Mainnet order NOT placed. Re-run with --confirm CONFIRM after checking "
                           "symbol, side, quantity, price, stop, target and risk above.")
    if env != "mainnet" and confirm != "CONFIRM":
        raise BinanceError("Order NOT placed. Re-run with --confirm CONFIRM (even on testnet — build the habit).")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("ping", help="public connectivity + server time (no key needed)")
    sub.add_parser("account", help="signed account read (read-only key is enough)")
    order = sub.add_parser("order", help="spot limit/market order (testnet default)")
    order.add_argument("--symbol", required=True)
    order.add_argument("--side", choices=["BUY", "SELL"], required=True)
    order.add_argument("--quantity", type=float, required=True)
    order.add_argument("--price", type=float, help="omit for MARKET")
    order.add_argument("--stop", type=float)
    order.add_argument("--target", type=float)
    order.add_argument("--risk-usdt", type=float)
    order.add_argument("--confirm", default="")
    oco = sub.add_parser("oco", help="spot OCO: take-profit limit + stop-loss")
    oco.add_argument("--symbol", required=True)
    oco.add_argument("--side", choices=["BUY", "SELL"], required=True)
    oco.add_argument("--quantity", type=float, required=True)
    oco.add_argument("--price", type=float, required=True, help="take-profit limit price")
    oco.add_argument("--stop-price", type=float, required=True, help="stop trigger")
    oco.add_argument("--stop-limit-price", type=float, required=True)
    oco.add_argument("--confirm", default="")
    fut = sub.add_parser("futures-order", help="USDT-M futures order, optional reduce-only SL/TP")
    fut.add_argument("--symbol", required=True)
    fut.add_argument("--side", choices=["BUY", "SELL"], required=True)
    fut.add_argument("--quantity", type=float, required=True)
    fut.add_argument("--price", type=float, help="omit for MARKET")
    fut.add_argument("--leverage", type=int, default=3)
    fut.add_argument("--margin-type", choices=["ISOLATED", "CROSSED"], default="ISOLATED")
    fut.add_argument("--reduce-only", action="store_true")
    fut.add_argument("--stop", type=float, help="also place reduce-only STOP_MARKET")
    fut.add_argument("--target", type=float, help="also place reduce-only TAKE_PROFIT_MARKET")
    fut.add_argument("--risk-usdt", type=float)
    fut.add_argument("--confirm", default="")
    args = ap.parse_args()

    client = BinanceClient()  # BINANCE_ENV, default testnet
    try:
        if args.cmd == "ping":
            print(f"Spot public server time: {client.server_time_ms()}")
            print(f"Futures public server time: {client.server_time_ms(futures=True)}")
            print(f"Signed environment: {client.env} (set BINANCE_ENV=mainnet only deliberately)")
            return 0
        if args.cmd == "account":
            acct = client.signed("GET", "/api/v3/account")
            balances = [b for b in acct.get("balances", []) if float(b["free"]) or float(b["locked"])]
            print(f"Environment: {client.env} | canTrade: {acct.get('canTrade')} | "
                  f"canWithdraw: {acct.get('canWithdraw')} (must be False for a trading key)")
            for b in balances:
                print(f"  {b['asset']}: free {b['free']} locked {b['locked']}")
            if acct.get("canWithdraw"):
                print("WARNING: this key can withdraw. Disable withdrawal permission immediately.")
            return 0
        if args.cmd == "order":
            filters = symbol_filters(client.spot_exchange_info(args.symbol), args.symbol)
            qty = round_down_to_step(args.quantity, filters["step_size"])
            price = round_down_to_step(args.price, filters["tick_size"]) if args.price else None
            if price:
                chk = check_min_notional(qty, price, filters["min_notional"])
                if not chk["ok"]:
                    print(f"Refused: notional {chk['notional']:.2f} below minNotional {chk['min_notional']:.2f}.")
                    return 2
            preview = preview_order(args.symbol.upper(), args.side, qty, price,
                                    args.stop, args.target, args.risk_usdt, client.env, "spot")
            require_confirmation(client.env, args.confirm, preview)
            params = {"symbol": args.symbol.upper(), "side": args.side, "quantity": qty}
            if price:
                params.update(type="LIMIT", timeInForce="GTC", price=price)
            else:
                params.update(type="MARKET")
            print(json.dumps(client.signed("POST", "/api/v3/order", params), indent=2))
            return 0
        if args.cmd == "oco":
            preview = preview_order(args.symbol.upper(), args.side, args.quantity, args.price,
                                    args.stop_price, args.price, None, client.env, "spot-oco")
            require_confirmation(client.env, args.confirm, preview)
            params = {"symbol": args.symbol.upper(), "side": args.side, "quantity": args.quantity,
                      "price": args.price, "stopPrice": args.stop_price,
                      "stopLimitPrice": args.stop_limit_price, "stopLimitTimeInForce": "GTC"}
            print(json.dumps(client.signed("POST", "/api/v3/order/oco", params), indent=2))
            return 0
        if args.cmd == "futures-order":
            if args.leverage > 5:
                print(f"WARNING: leverage {args.leverage}x is above the 2x-5x default guidance.")
            preview = preview_order(args.symbol.upper(), args.side, args.quantity, args.price,
                                    args.stop, args.target, args.risk_usdt, client.env, "futures")
            preview.update(leverage=args.leverage, margin_type=args.margin_type,
                           reduce_only=args.reduce_only, position_mode="one-way (check your account setting)")
            require_confirmation(client.env, args.confirm, preview)
            # Margin type/leverage first; ignore 'already set' style errors loudly, not silently.
            for path, params in (
                ("/fapi/v1/marginType", {"symbol": args.symbol.upper(), "marginType": args.margin_type}),
                ("/fapi/v1/leverage", {"symbol": args.symbol.upper(), "leverage": args.leverage}),
            ):
                try:
                    client.signed("POST", path, params, futures=True)
                except BinanceError as e:
                    print(f"Note: {path} -> {e}")
            params = {"symbol": args.symbol.upper(), "side": args.side, "quantity": args.quantity}
            if args.price:
                params.update(type="LIMIT", timeInForce="GTC", price=args.price)
            else:
                params.update(type="MARKET")
            if args.reduce_only:
                params["reduceOnly"] = "true"
            print(json.dumps(client.signed("POST", "/fapi/v1/order", params, futures=True), indent=2))
            close_side = "SELL" if args.side == "BUY" else "BUY"
            for label, otype, lvl in (("stop", "STOP_MARKET", args.stop),
                                      ("target", "TAKE_PROFIT_MARKET", args.target)):
                if lvl:
                    p = {"symbol": args.symbol.upper(), "side": close_side, "type": otype,
                         "stopPrice": lvl, "closePosition": "true"}
                    print(label, json.dumps(client.signed("POST", "/fapi/v1/order", p, futures=True)))
            return 0
    except BinanceError as e:
        print(f"Broker: {e}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
