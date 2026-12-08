"""Binance public/signed REST client. Standard library only.

Safety defaults:
- Public spot data uses data-api.binance.vision (works where api.binance.com
  returns HTTP 451). Futures public data uses fapi.binance.com.
- Signed requests default to Spot Testnet. Mainnet must be opted into
  explicitly by the caller (see trader-broker).
- API keys come from environment variables only and are never logged.
- HTTP 429 -> exponential backoff. HTTP 418 -> stop immediately (IP ban).
- No withdrawal endpoint exists anywhere in this codebase, by design.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

SPOT_PUBLIC = "https://data-api.binance.vision"
SPOT_MAINNET = "https://api.binance.com"
SPOT_TESTNET = "https://testnet.binance.vision"
FUTURES_MAINNET = "https://fapi.binance.com"
# Same official Binance domain serving /fapi and /futures/data paths; used
# only as a public-data fallback when fapi returns HTTP 451 (verified live).
FUTURES_PUBLIC_FALLBACK = "https://www.binance.com"
FUTURES_TESTNET = "https://testnet.binancefuture.com"

# Plain-English explanations for common Binance error codes.
ERROR_HINTS = {
    -1003: "Too many requests / rate limit. Wait, then retry slowly.",
    -1013: "Order rejected by a filter: check LOT_SIZE, PRICE_FILTER and MIN_NOTIONAL from exchangeInfo.",
    -1021: "Timestamp outside recvWindow. Sync server time and retry.",
    -1022: "Invalid signature. Check the API secret (never paste it into chat/logs).",
    -1100: "Illegal character in a parameter.",
    -1102: "A mandatory parameter was missing or empty.",
    -1111: "Precision too high. Round quantity/price to stepSize/tickSize from exchangeInfo.",
    -1121: "Invalid symbol. Check the pair exists (e.g. BTCUSDT) and is still listed.",
    -2010: "Order rejected: usually insufficient balance or a filter failure.",
    -2011: "Cancel rejected: order is unknown, already filled, or already cancelled.",
    -2013: "Order does not exist.",
    -2015: "Invalid API key, IP, or permissions. Check key restrictions (never enable withdrawals).",
    -4164: "Order notional below the minimum. Increase size or skip the trade.",
    -4120: "Conditional order sent to the wrong endpoint. Futures SL/TP must use /fapi/v1/algoOrder with triggerPrice.",
}



def load_dotenv(paths=(".env",)):
    """Load KEY=VALUE pairs from .env into os.environ (never overriding real
    environment variables, never printing values). Returns keys loaded."""
    loaded = []
    for path in paths:
        try:
            lines = Path(path).read_text().splitlines()
        except OSError:
            continue
        for line in lines:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key, value = key.strip(), value.strip().strip("'\"")
            if key and key not in os.environ:
                os.environ[key] = value
                loaded.append(key)
    return loaded


def format_decimal(value):
    """Format a float for Binance params without scientific notation
    (1e-05 -> '0.00001'), which the API can reject."""
    from decimal import Decimal
    return format(Decimal(str(value)).normalize(), "f")


class BinanceError(RuntimeError):
    def __init__(self, message, status=None, code=None):
        super().__init__(message)
        self.status = status
        self.code = code


def _request(method, url, params=None, headers=None, timeout=20, retries=3):
    params = dict(params or {})
    body = None
    hdrs = {"User-Agent": "binance-day-trader-skill/1.2.0", "Accept": "application/json"}
    if headers:
        hdrs.update(headers)
    if method == "GET":
        if params:
            url = url + "?" + urllib.parse.urlencode(params)
    else:
        body = urllib.parse.urlencode(params).encode()
        hdrs["Content-Type"] = "application/x-www-form-urlencoded"
    delay = 1.0
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, data=body, headers=hdrs, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode()
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as e:
            raw = e.read().decode(errors="replace")
            code, msg = None, raw[:300]
            try:
                payload = json.loads(raw)
                code, msg = payload.get("code"), payload.get("msg", msg)
            except (ValueError, AttributeError):
                pass
            if e.code == 418:
                raise BinanceError(
                    "HTTP 418: Binance IP ban in effect. STOP all requests and wait for the ban to lift.",
                    status=418, code=code)
            if e.code == 451:
                raise BinanceError(
                    "HTTP 451: geo-restricted in this region. Public spot data falls back to "
                    "data-api.binance.vision; signed/mainnet access may be unavailable here. "
                    "Note Binance.US is a separate exchange with different pairs and keys.",
                    status=451, code=code)
            if e.code == 429 and attempt < retries:
                retry_after = e.headers.get("Retry-After")
                time.sleep(float(retry_after) if retry_after else delay)
                delay *= 2
                continue
            hint = ERROR_HINTS.get(code, "")
            raise BinanceError(f"Binance error {code}: {msg}. {hint}".strip(),
                               status=e.code, code=code)
        except urllib.error.URLError as e:
            if attempt < retries:
                time.sleep(delay)
                delay *= 2
                continue
            raise BinanceError(f"Network error reaching Binance: {e.reason}")
    raise BinanceError("Request failed after retries (rate limited).")



def _futures_public_get(path, params=None):
    """Futures public data: fapi first, www.binance.com fallback on 451."""
    try:
        return _request("GET", FUTURES_MAINNET + path, params)
    except BinanceError as e:
        if e.status == 451:
            return _request("GET", FUTURES_PUBLIC_FALLBACK + path, params)
        raise


class BinanceClient:
    """Public data needs no key. Signed calls read keys from the environment."""

    def __init__(self, env=None):
        load_dotenv()
        # env: "testnet" (default) or "mainnet" — only affects signed calls.
        self.env = (env or os.environ.get("BINANCE_ENV") or "testnet").lower()
        if self.env not in ("testnet", "mainnet"):
            raise BinanceError("BINANCE_ENV must be 'testnet' or 'mainnet'.")
        self._time_offset_ms = None

    # ---- public spot (data-api host, no key) ----
    def spot_tickers_24h(self):
        return _request("GET", f"{SPOT_PUBLIC}/api/v3/ticker/24hr")

    def spot_klines(self, symbol, interval="1h", limit=500, start_ms=None, end_ms=None):
        params = {"symbol": symbol.upper(), "interval": interval, "limit": min(int(limit), 1000)}
        if start_ms:
            params["startTime"] = int(start_ms)
        if end_ms:
            params["endTime"] = int(end_ms)
        return _request("GET", f"{SPOT_PUBLIC}/api/v3/klines", params)

    def spot_exchange_info(self, symbol=None):
        params = {"symbol": symbol.upper()} if symbol else {}
        return _request("GET", f"{SPOT_PUBLIC}/api/v3/exchangeInfo", params)

    def spot_depth(self, symbol, limit=20):
        return _request("GET", f"{SPOT_PUBLIC}/api/v3/depth",
                        {"symbol": symbol.upper(), "limit": limit})

    # ---- public futures ----
    def futures_premium_index(self, symbol=None):
        params = {"symbol": symbol.upper()} if symbol else {}
        return _futures_public_get("/fapi/v1/premiumIndex", params)

    def futures_open_interest(self, symbol):
        return _futures_public_get("/fapi/v1/openInterest", {"symbol": symbol.upper()})

    def futures_oi_hist(self, symbol, period="1h", limit=24):
        return _futures_public_get("/futures/data/openInterestHist", {"symbol": symbol.upper(), "period": period, "limit": limit})

    def futures_long_short_ratio(self, symbol, period="1h", limit=24):
        return _futures_public_get("/futures/data/globalLongShortAccountRatio", {"symbol": symbol.upper(), "period": period, "limit": limit})

    def futures_top_account_ratio(self, symbol, period="1h", limit=24):
        return _futures_public_get("/futures/data/topLongShortAccountRatio", {"symbol": symbol.upper(), "period": period, "limit": limit})

    def futures_top_position_ratio(self, symbol, period="1h", limit=24):
        return _futures_public_get("/futures/data/topLongShortPositionRatio", {"symbol": symbol.upper(), "period": period, "limit": limit})

    def futures_taker_ratio(self, symbol, period="1h", limit=24):
        return _futures_public_get("/futures/data/takerlongshortRatio", {"symbol": symbol.upper(), "period": period, "limit": limit})

    def futures_klines(self, symbol, interval="1h", limit=500, start_ms=None, end_ms=None):
        params = {"symbol": symbol.upper(), "interval": interval, "limit": min(int(limit), 1500)}
        if start_ms:
            params["startTime"] = int(start_ms)
        if end_ms:
            params["endTime"] = int(end_ms)
        return _futures_public_get("/fapi/v1/klines", params)

    def futures_exchange_info(self):
        return _futures_public_get("/fapi/v1/exchangeInfo")

    # ---- public on-chain smart-money signals (BSC/Solana, no key) ----
    def smart_money_signals(self, chain_id="56", page=1, page_size=50):
        """Binance Web3 smart-money feed. Clean-room client for the public
        endpoint documented by binance/binance-skills-hub trading-signal.
        chain_id: "56" = BSC, "CT_501" = Solana. page_size capped at 100."""
        url = ("https://web3.binance.com/bapi/defi/v1/public/wallet-direct"
               "/buw/wallet/web/signal/smart-money/ai")
        body = json.dumps({"chainId": str(chain_id), "page": int(page),
                           "pageSize": min(int(page_size), 100)}).encode()
        req = urllib.request.Request(
            url, data=body, method="POST",
            headers={"User-Agent": "binance-day-trader-skill/1.2.0",
                     "Content-Type": "application/json",
                     "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                payload = json.loads(resp.read().decode())
        except urllib.error.HTTPError as e:
            raise BinanceError(f"Smart-money feed HTTP {e.code}", status=e.code)
        except urllib.error.URLError as e:
            raise BinanceError(f"Network error reaching smart-money feed: {e.reason}")
        if str(payload.get("code")) not in ("000000", "0"):
            raise BinanceError(f"Smart-money feed error {payload.get('code')}: "
                               f"{payload.get('message')}")
        return payload.get("data") or []

    # ---- signed (keys from env only) ----
    def _keys(self):
        if self.env == "testnet":
            key = os.environ.get("BINANCE_TESTNET_API_KEY") or os.environ.get("BINANCE_API_KEY")
            secret = os.environ.get("BINANCE_TESTNET_API_SECRET") or os.environ.get("BINANCE_API_SECRET")
        else:
            key = os.environ.get("BINANCE_API_KEY")
            secret = os.environ.get("BINANCE_API_SECRET")
        if not key or not secret:
            raise BinanceError(
                "No API key in environment. Set BINANCE_TESTNET_API_KEY / "
                "BINANCE_TESTNET_API_SECRET (testnet) or BINANCE_API_KEY / "
                "BINANCE_API_SECRET (mainnet). Never hardcode or paste keys in chat. "
                "Start read-only; add trading permission second; NEVER enable withdrawals.")
        return key, secret

    def server_time_ms(self, futures=False):
        if futures:
            return int(_futures_public_get("/fapi/v1/time")["serverTime"])
        return int(_request("GET", SPOT_PUBLIC + "/api/v3/time")["serverTime"])

    def _synced_now_ms(self, futures=False):
        if self._time_offset_ms is None:
            self._time_offset_ms = self.server_time_ms(futures) - int(time.time() * 1000)
        return int(time.time() * 1000) + self._time_offset_ms

    def signed(self, method, path, params=None, futures=False):
        key, secret = self._keys()
        if futures:
            host = FUTURES_TESTNET if self.env == "testnet" else FUTURES_MAINNET
        else:
            host = SPOT_TESTNET if self.env == "testnet" else SPOT_MAINNET
        params = dict(params or {})
        for k, v in list(params.items()):
            if isinstance(v, float):
                params[k] = format_decimal(v)
        params["timestamp"] = self._synced_now_ms(futures)
        params.setdefault("recvWindow", 5000)
        query = urllib.parse.urlencode(params)
        signature = hmac.new(secret.encode(), query.encode(), hashlib.sha256).hexdigest()
        params["signature"] = signature
        return _request(method, host + path, params, headers={"X-MBX-APIKEY": key})


def parse_klines(raw):
    """Binance kline arrays -> list of dicts with float OHLCV."""
    out = []
    for k in raw:
        out.append({
            "open_time": int(k[0]), "open": float(k[1]), "high": float(k[2]),
            "low": float(k[3]), "close": float(k[4]), "volume": float(k[5]),
            "close_time": int(k[6]), "quote_volume": float(k[7]),
            "trades": int(k[8]),
        })
    return out


def closed_klines(klines, now_ms=None):
    """Drop the still-forming candle. Signals use closes only, never wicks
    of an unfinished candle."""
    now_ms = now_ms or int(time.time() * 1000)
    return [k for k in klines if k["close_time"] < now_ms]


def symbol_filters(exchange_info, symbol):
    """Extract tickSize/stepSize/minNotional for a symbol. Never hardcode these."""
    for s in exchange_info.get("symbols", []):
        if s.get("symbol") == symbol.upper():
            f = {x["filterType"]: x for x in s.get("filters", [])}
            return {
                "status": s.get("status"),
                "base": s.get("baseAsset"), "quote": s.get("quoteAsset"),
                "tick_size": float(f.get("PRICE_FILTER", {}).get("tickSize", 0) or 0),
                "step_size": float(f.get("LOT_SIZE", {}).get("stepSize", 0) or 0),
                "min_qty": float(f.get("LOT_SIZE", {}).get("minQty", 0) or 0),
                "min_notional": float(
                    (f.get("NOTIONAL") or f.get("MIN_NOTIONAL") or {}).get("minNotional", 0) or 0),
            }
    raise BinanceError(f"Symbol {symbol} not found in exchangeInfo (delisted or wrong pair?).")
