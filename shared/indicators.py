"""Technical indicators on closed candles. Pure functions, no I/O."""
from __future__ import annotations


def ema(values, period):
    if len(values) < period:
        return [None] * len(values)
    k = 2 / (period + 1)
    out = [None] * (period - 1)
    seed = sum(values[:period]) / period
    out.append(seed)
    prev = seed
    for v in values[period:]:
        prev = v * k + prev * (1 - k)
        out.append(prev)
    return out


def sma(values, period):
    out = []
    for i in range(len(values)):
        out.append(sum(values[i - period + 1:i + 1]) / period if i >= period - 1 else None)
    return out


def rsi(closes, period=14):
    """Wilder RSI. Returns list aligned with closes (None until seeded)."""
    out = [None] * len(closes)
    if len(closes) <= period:
        return out
    gains, losses = [], []
    for i in range(1, period + 1):
        d = closes[i] - closes[i - 1]
        gains.append(max(d, 0.0))
        losses.append(max(-d, 0.0))
    avg_gain, avg_loss = sum(gains) / period, sum(losses) / period
    out[period] = 100.0 if avg_loss == 0 else 100 - 100 / (1 + avg_gain / avg_loss)
    for i in range(period + 1, len(closes)):
        d = closes[i] - closes[i - 1]
        avg_gain = (avg_gain * (period - 1) + max(d, 0.0)) / period
        avg_loss = (avg_loss * (period - 1) + max(-d, 0.0)) / period
        out[i] = 100.0 if avg_loss == 0 else 100 - 100 / (1 + avg_gain / avg_loss)
    return out


def macd(closes, fast=12, slow=26, signal=9):
    ef, es = ema(closes, fast), ema(closes, slow)
    line = [(a - b) if (a is not None and b is not None) else None for a, b in zip(ef, es)]
    vals = [v for v in line if v is not None]
    sig_vals = ema(vals, signal)
    sig, hist = [None] * len(closes), [None] * len(closes)
    offset = len(closes) - len(vals)
    for i, s in enumerate(sig_vals):
        sig[offset + i] = s
        if s is not None and line[offset + i] is not None:
            hist[offset + i] = line[offset + i] - s
    return line, sig, hist


def atr(klines, period=14):
    """Wilder ATR from kline dicts."""
    out = [None] * len(klines)
    if len(klines) <= period:
        return out
    trs = []
    for i in range(1, len(klines)):
        h, l, pc = klines[i]["high"], klines[i]["low"], klines[i - 1]["close"]
        trs.append(max(h - l, abs(h - pc), abs(l - pc)))
    prev = sum(trs[:period]) / period
    out[period] = prev
    for i in range(period, len(trs)):
        prev = (prev * (period - 1) + trs[i]) / period
        out[i + 1] = prev
    return out


def vwap(klines):
    """Cumulative VWAP over the supplied window (typical price x volume)."""
    out, cum_pv, cum_v = [], 0.0, 0.0
    for k in klines:
        typical = (k["high"] + k["low"] + k["close"]) / 3
        cum_pv += typical * k["volume"]
        cum_v += k["volume"]
        out.append(cum_pv / cum_v if cum_v else None)
    return out


def swing_points(klines, lookback=2):
    """Fractal swing highs/lows: (index, price) lists."""
    highs, lows = [], []
    for i in range(lookback, len(klines) - lookback):
        window = klines[i - lookback:i + lookback + 1]
        if klines[i]["high"] == max(k["high"] for k in window):
            highs.append((i, klines[i]["high"]))
        if klines[i]["low"] == min(k["low"] for k in window):
            lows.append((i, klines[i]["low"]))
    return highs, lows


def structure(klines):
    """Higher-highs/higher-lows read from the last two swings each side."""
    highs, lows = swing_points(klines)
    if len(highs) < 2 or len(lows) < 2:
        return "insufficient swings"
    hh = highs[-1][1] > highs[-2][1]
    hl = lows[-1][1] > lows[-2][1]
    lh = highs[-1][1] < highs[-2][1]
    ll = lows[-1][1] < lows[-2][1]
    if hh and hl:
        return "uptrend (HH+HL)"
    if lh and ll:
        return "downtrend (LH+LL)"
    return "range / mixed structure"


def last(values):
    for v in reversed(values):
        if v is not None:
            return v
    return None
