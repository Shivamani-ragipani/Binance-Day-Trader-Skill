# binance-day-trader-skill

An 11-skill core trading workflow (plus one optional on-chain skill) for Binance crypto markets, rebuilt natively
from [Jakeschincariol/day-trader-skill](https://github.com/Jakeschincariol/day-trader-skill)
(US stocks) — not a find-and-replace of tickers. Every skill works against
live Binance **public** data out of the box, with **paper trading / testnet
as the default** and real-money orders behind an explicit typed confirmation.

> **Disclaimer:** Educational tool, not financial advice. Most day traders
> lose money. No profit guarantees, no price predictions stated as fact.
> Probabilities and invalidation are always shown, and *waiting is a
> position* — a no-trade result is a valid output. You are responsible for
> your own trades.

## What changed from stocks to Binance

- **Data:** Binance public REST. Spot klines/tickers/depth from
  `data-api.binance.vision` (works where `api.binance.com` returns HTTP 451);
  futures funding/open-interest/long-short/mark price from
  `fapi.binance.com`. No Yahoo Finance, no API key for public data.
- **Market structure:** 24/7. No market hours, earnings calendar or PDT rule.
  Candle closes (15m/1h/4h/1d) anchor the workflow; funding settles
  00:00/08:00/16:00 UTC.
- **Symbols:** `BTCUSDT` format. Tick size, step size and `minNotional` are
  always read from `exchangeInfo` — never hardcoded.
- **Instruments:** Spot **and** USDT-M Futures (leverage, isolated/cross
  margin, liquidation price, funding cost, reduce-only, position mode).
  Default leverage guidance 2x–5x, hard warning above.
- **Costs:** real fees (0.1% spot maker/taker, less with BNB; futures tiers)
  plus slippage in every backtest and paper trade.
- **Crypto-native context:** funding extremes (crowding veto), open interest,
  top-trader long/short ratio, BTC dominance, Fear & Greed, liquidation
  awareness — replacing earnings and sector rotation.

## The skills (11 core + 1 optional)

| # | Skill | What it does |
|---|-------|--------------|
| 1 | trader-scanner | Liquid USDT pairs ranked by breakout/EMA/volume; trigger level per coin |
| 2 | trader-analyst | Multi-timeframe TA (EMA/RSI/MACD/ATR/VWAP/structure), bias with numbers |
| 3 | trader-entry | Closes-only trigger, funding-crowding veto, pre-trade checklist |
| 4 | trader-exit | TP1/TP2, breakeven, trailing, time exit, invalidation — before entry |
| 5 | trader-risk | Sizing = risk ÷ stop distance; 1% default, 1.5R gate, liquidation check |
| 6 | trader-budget | Daily/weekly caps (stop-trading rules) + trade journal |
| 7 | trader-broker | Signed API, testnet default, mainnet behind `CONFIRM`, OCO + futures SL/TP |
| 8 | trader-news | Fear & Greed, BTC dominance, funding extremes, CPI/FOMC stay-out rule |
| 9 | trader-alerts | Trigger/funding alerts checked on candle closes, not ticks |
| 10 | trader-timemachine | Backtester: real history, no lookahead, fees+slippage, honest sample labels |
| 11 | trader-whale | Top-trader positioning as a crowding gauge (replaces trader-pelosi) |
| 12 | trader-smartmoney *(optional)* | On-chain smart-money signals (BSC/Solana), hard-filtered, spot-liquidity cross-check |

## Install

Requires Python 3.10+. **Standard library only** — nothing to pip install.

```bash
git clone https://github.com/Shivamani-ragipani/Binance-Day-Trader-Skill.git
cd Binance-Day-Trader-Skill
python3 -m unittest discover -s tests -v   # sizing/backtest math tests
bash scripts/install.sh                     # optional: copy skills to ~/.claude/skills
```

Scripts run directly from the repo too; each finds `shared/` relative to
itself (repo layout and installed layout both work).

## Quick start: a full trading day

```bash
# 1. Context first
python3 skills/trader-news/news.py
python3 skills/trader-budget/budget.py budget --account 1000

# 2. Scan, then analyse the best candidate
python3 skills/trader-scanner/scan.py --interval 4h
python3 skills/trader-analyst/analyst.py BTCUSDT

# 3. Entry gate (closes only + funding veto). NO TRADE is a valid answer.
python3 skills/trader-entry/entry.py BTCUSDT --direction long --interval 1h
python3 skills/trader-whale/whale.py BTCUSDT        # how crowded is my side?

# 4. Plan exits, then size. Both can refuse the trade.
python3 skills/trader-exit/exit.py --entry 100000 --stop 97000
python3 skills/trader-risk/risk.py --account 1000 --entry 100000 --stop 97000 \
    --target 104500 --symbol BTCUSDT

# 5. Backtest the setup before trusting it
python3 skills/trader-timemachine/timemachine.py BTCUSDT --interval 4h --candles 1000 --direction both

# 6. Paper/testnet order (default). Mainnet needs BINANCE_ENV=mainnet + CONFIRM.
python3 skills/trader-broker/broker.py ping
python3 skills/trader-broker/broker.py order --symbol BTCUSDT --side BUY \
    --quantity 0.001 --price 90000 --stop 87000 --target 94500 --risk-usdt 10
#    ^ prints the full order and refuses until you add --confirm CONFIRM

# 7. Journal it, whatever happened
python3 skills/trader-budget/budget.py add --coin BTCUSDT --direction long \
    --entry 100000 --exit 104500 --leverage 1 --reason "4h breakout close" \
    --risk-usdt 10 --reward-usdt 15 --pnl-usdt 15 --lesson "waited for close" --confidence 7
python3 skills/trader-budget/budget.py summary --account 1000

# Optional: on-chain smart-money discovery (BSC/Solana, highest risk)
python3 skills/trader-smartmoney/smartmoney.py --chain bsc --show-rejected

# Alerts on closes (cron at 15m/1h/4h boundaries, or --watch 300)
python3 skills/trader-alerts/alerts.py --example > trader/alerts.json  # edit levels first
python3 skills/trader-alerts/alerts.py --config trader/alerts.json
```

## Safety (non-negotiable)

- API keys **only** from environment variables; `.env` is gitignored,
  `.env.example` has placeholders. Keys are never hardcoded or logged.
- **Paper/testnet is the default everywhere.** Mainnet orders require
  `BINANCE_ENV=mainnet` *and* `--confirm CONFIRM` per order, with the full
  order (symbol, side, quantity, price, stop, target, risk) shown first.
- Start with a **read-only** key. Add trading permission second.
  **Withdrawal permission must never be requested, enabled or used** — there
  is no withdrawal code in this repo.
- Rate limits: exponential backoff on 429, **full stop on 418** (IP ban).
- Geo-restrictions: HTTP 451 falls back to `data-api.binance.vision` for
  public data. Binance.US is a separate exchange (different pairs/keys).
- Precision: quantity/price rounded to step/tick size from `exchangeInfo`;
  `minNotional` checked before placing; Binance error codes explained in
  plain English.
- Leverage: liquidation price shown next to every futures plan; plans where
  liquidation sits inside/near the stop are refused.
- Edge cases documented in every skill: stablecoin depeg, exchange downtime,
  websocket disconnects, delisting, new-listing volatility, funding spikes,
  flash wicks that hunt stops.

## Honest limitations

- The built-in backtest strategies are **teaching examples, not proven edge**:
  on BTC 4h history they have printed negative expectancy. The value of this
  pack is workflow + guardrails. Backtest your own rules before trusting any.
- Signed broker paths (spot/OCO/futures orders) follow current Binance API
  docs (orderList OCO; futures Algo Service) and their refusal logic is
  tested, but **no order has been placed through them yet** — prove them on
  testnet with your own keys before mainnet.
- Liquidation price is an approximation; confirm the exact figure on Binance.
- No websocket streaming; alerts poll on closes (cron or `--watch`).
- trader-smartmoney is discovery only: in live testing the BSC/Solana feeds
  were dominated by stale, fully-exited, high-tax/wash-traded meme signals
  that the filters correctly rejected. Treat any survivor as untrusted
  until it passes the full analyst/entry/exit/risk chain.

## Examples

`examples/` contains dated sample outputs captured from **real runs against
live Binance public data** — no invented numbers. Re-run the commands for
current values; markets move.

## License

MIT. Inspired by and structurally based on
[Jakeschincariol/day-trader-skill](https://github.com/Jakeschincariol/day-trader-skill) (MIT).
Not affiliated with Binance.
