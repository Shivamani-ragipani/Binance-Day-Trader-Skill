"""Position sizing, R:R, precision and liquidation math. Pure functions.

The one formula that matters: quantity = risk_budget / stop_distance.
Risk is defined by the stop, never by leverage. Leverage only changes how
much margin is locked and where liquidation sits.
"""
from __future__ import annotations

from decimal import Decimal, ROUND_DOWN


def position_size(account_usdt, risk_pct, entry, stop, direction="long"):
    if account_usdt <= 0:
        raise ValueError("account balance must be positive")
    if risk_pct <= 0:
        raise ValueError("risk_pct must be positive")
    distance = abs(entry - stop)
    if distance == 0:
        raise ValueError("stop must differ from entry")
    if direction == "long" and stop >= entry:
        raise ValueError("long stop must be below entry")
    if direction == "short" and stop <= entry:
        raise ValueError("short stop must be above entry")
    risk_usdt = account_usdt * risk_pct / 100.0
    qty = risk_usdt / distance
    return {
        "risk_usdt": risk_usdt,
        "stop_distance": distance,
        "stop_distance_pct": distance / entry * 100.0,
        "quantity": qty,
        "notional_usdt": qty * entry,
    }


def reward_risk(entry, stop, target):
    risk = abs(entry - stop)
    if risk == 0:
        raise ValueError("stop must differ from entry")
    return abs(target - entry) / risk


def round_down_to_step(value, step):
    """Floor `value` to a multiple of `step` (LOT_SIZE / PRICE_FILTER safe).
    Uses Decimal so 0.001 steps don't produce 1.2340000000001."""
    if step <= 0:
        return float(value)
    d_value, d_step = Decimal(str(value)), Decimal(str(step))
    units = (d_value / d_step).to_integral_value(rounding=ROUND_DOWN)
    return float(units * d_step)


def check_min_notional(quantity, price, min_notional):
    notional = quantity * price
    return {"notional": notional, "min_notional": min_notional,
            "ok": min_notional <= 0 or notional >= min_notional}


def approx_liquidation_price(entry, leverage, direction="long", maintenance_margin_rate=0.005):
    """Isolated-margin approximation. The exchange's exact figure depends on
    tier/maintenance margin and fees — always confirm on Binance before
    trading. The rule enforced here: liquidation must sit FAR beyond the stop.
    """
    if leverage <= 0:
        raise ValueError("leverage must be positive")
    if direction == "long":
        return entry * (1 - 1 / leverage + maintenance_margin_rate)
    return entry * (1 + 1 / leverage - maintenance_margin_rate)


def liquidation_check(entry, stop, leverage, direction="long", min_buffer_pct=50.0):
    """Liquidation distance must exceed stop distance by >= min_buffer_pct."""
    liq = approx_liquidation_price(entry, leverage, direction)
    stop_dist = abs(entry - stop)
    liq_dist = abs(entry - liq)
    buffer_pct = (liq_dist / stop_dist - 1) * 100 if stop_dist else 0.0
    beyond_stop = (liq < stop) if direction == "long" else (liq > stop)
    return {
        "liquidation_price_approx": liq,
        "stop_distance": stop_dist,
        "liquidation_distance": liq_dist,
        "buffer_pct": buffer_pct,
        "ok": beyond_stop and buffer_pct >= min_buffer_pct,
    }


def funding_cost(notional_usdt, funding_rate, periods=1):
    """Funding settles 00:00/08:00/16:00 UTC. Positive rate: longs pay shorts."""
    return notional_usdt * funding_rate * periods


def apply_fees_slippage(price, side, fee_pct=0.1, slippage_pct=0.02):
    """Effective fill price after taker fee + slippage (both in %)."""
    adj = (fee_pct + slippage_pct) / 100.0
    return price * (1 + adj) if side == "buy" else price * (1 - adj)
