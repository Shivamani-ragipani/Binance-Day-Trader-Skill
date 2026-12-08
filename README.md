<div align="center">

# 📈 Binance Day Trader Skill

### 12 AI-agent skills for disciplined Binance day trading — scan, analyse, plan, size, backtest, journal.

**Spot + USDT-M Futures · Live public data · Paper trading by default · Python standard library only**

[![Tests](https://github.com/Shivamani-ragipani/Binance-Day-Trader-Skill/actions/workflows/tests.yml/badge.svg)](https://github.com/Shivamani-ragipani/Binance-Day-Trader-Skill/actions/workflows/tests.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Dependencies: none](https://img.shields.io/badge/dependencies-none-brightgreen.svg)](#install)
[![Paper trading default](https://img.shields.io/badge/default-paper%20%2F%20testnet-orange.svg)](#safety-non-negotiable)
[![GitHub stars](https://img.shields.io/github/stars/Shivamani-ragipani/Binance-Day-Trader-Skill?style=social)](https://github.com/Shivamani-ragipani/Binance-Day-Trader-Skill)

[Install](#install) · [Use with your AI tool](#use-it-with-your-ai-tool) · [The 12 skills](#the-12-skills) · [A full trading day](#quick-start-a-full-trading-day) · [Safety](#safety-non-negotiable) · [Examples](examples/)

</div>

---

> **Educational tool, not financial advice.** Most day traders lose money.
> No profit guarantees, no price predictions stated as fact. Probabilities
> and invalidation are always shown, and *waiting is a position* — a
> no-trade result is a valid output. You are responsible for your own trades.

**Binance Day Trader Skill** turns your AI agent — Claude, Muse, Codex,
Cursor, or any tool that can read a `SKILL.md` and run Python — into a
disciplined Binance trading desk. It is a complete day-trading workflow
rebuilt natively for crypto from
[Jakeschincariol/day-trader-skill](https://github.com/Jakeschincariol/day-trader-skill)
(US stocks): not a find-and-replace of tickers, but a rethink for a market
that trades 24/7, settles funding every 8 hours, and liquidates the
careless.

Every skill works against **live Binance public data out of the box — no
API key, no pip installs**. Paper trading / testnet is the default
everywhere; real-money orders sit behind an explicit typed confirmation.

## Why this exists

AI agents are great at sounding confident about trades and terrible at
discipline. This pack gives the agent a process it cannot skip:

```mermaid
flowchart LR
    A[📰 News<br/>context] --> B[🔍 Scanner<br/>watchlist]
    B --> C[📊 Analyst<br/>multi-TF bias]
    C --> D[🎯 Entry<br/>closes + funding veto]
    D -->|checklist fails| Z[⏸️ NO TRADE<br/>waiting is a position]
    D -->|armed| E[🚪 Exit plan<br/>TP / stop / invalidation]
    E --> F[⚖️ Risk<br/>size = risk ÷ stop]
    F -->|R:R &lt; 1.5 or liquidation too close| Z
    F --> G[💰 Budget<br/>daily caps]
    G --> H[🏦 Broker<br/>testnet default, CONFIRM for mainnet]
    H --> I[📓 Journal<br/>every trade, every lesson]
    J[🐋 Whale] -.context.-> D
    K[🧠 Smart-money] -.discovery.-> B
    L[⏰ Alerts] -.closes only.-> D
    M[🕰️ Timemachine] -.backtest first.-> D
```

A failure at any gate means **no trade** — and the skills say so, with
reasons, instead of inventing a setup.

## The 12 skills

| # | Skill | What it does |
|---|-------|--------------|
| 1 | 🔍 **trader-scanner** | Liquid USDT pairs ranked by breakout / EMA alignment / volume expansion, falling-knife penalty, exact trigger level per coin |
| 2 | 📊 **trader-analyst** | Multi-timeframe technical analysis (EMA 20/50/200, RSI, MACD, ATR, VWAP, market structure) — bias with the numbers behind it |
| 3 | 🎯 **trader-entry** | Closes-only trigger discipline, funding-crowding veto, flush-trap detection, pre-trade checklist |
| 4 | 🚪 **trader-exit** | TP1/TP2, breakeven move, trailing stop, time exit, invalidation — planned *before* entry |
| 5 | ⚖️ **trader-risk** | Position sizing (`quantity = risk ÷ stop distance`), 1% default risk, 1.5R gate, liquidation-distance check, exchangeInfo precision |
| 6 | 💰 **trader-budget** | Daily/weekly/monthly loss caps as stop-trading rules + a trade journal that forces a lesson per trade |
| 7 | 🏦 **trader-broker** | Signed Binance API: testnet by default, mainnet only behind typed `CONFIRM`, spot orderList OCO, futures Algo Service SL/TP |
| 8 | 📰 **trader-news** | Fear & Greed, BTC dominance, funding extremes, CPI/FOMC stay-out rule, listing/delisting awareness |
| 9 | ⏰ **trader-alerts** | Price-level and funding-extreme alerts checked on candle closes, not ticks — cron or `--watch` |
| 10 | 🕰️ **trader-timemachine** | Backtester on real Binance history: paginated klines, no lookahead, fees + slippage, honest sample-size labels |
| 11 | 🐋 **trader-whale** | Top-trader positioning, long/short ratios and open interest as a crowding gauge — never a copy signal |
| 12 | 🧠 **trader-smartmoney** *(optional)* | On-chain smart-money signals (BSC/Solana) with hard quality filters and a Binance spot-liquidity cross-check |

Each skill is a folder with `SKILL.md` (when to use, workflow, rules),
`skill.yaml`, and a working Python script. Shared code lives in `shared/`:
a Binance client (geo-fallbacks, rate-limit backoff, HMAC signing),
indicators, and risk math — **standard library only**.

## Install

Requires **Python 3.10+**. Nothing to pip install.

```bash
git clone https://github.com/Shivamani-ragipani/Binance-Day-Trader-Skill.git
cd Binance-Day-Trader-Skill
python3 -m unittest discover -s tests -v   # 41 tests, offline, no keys
```

Scripts run directly from the repo:

```bash
python3 skills/trader-scanner/scan.py --interval 4h
python3 skills/trader-analyst/analyst.py BTCUSDT
python3 skills/trader-entry/entry.py BTCUSDT --direction long --interval 1h
```

## Use it with your AI tool

### Claude Code

```bash
bash scripts/install.sh    # copies all 12 skills + shared/ to ~/.claude/skills
```

Restart Claude Code, then just talk to it:

> "Scan Binance for setups on the 4h, analyse the best candidate, and tell
> me if a trade is armed. If the checklist fails, say no trade and why."

> "Size a BTC long: account 1000 USDT, entry 100000, stop 97000, target
> 104500. Refuse it if R:R is under 1.5."

### Muse / Muse

Give Muse this repository (link or zip) and say:

> "Install the Binance Day Trader Skill pack from this repo. Read every
> `skills/*/SKILL.md`, run the tests, then use the scanner → analyst →
> entry → exit → risk workflow whenever I ask about a Binance trade.
> Paper trading only unless I explicitly confirm a mainnet order."

### Codex, Cursor, Windsurf and other coding agents

Clone the repo into your workspace. The included [`AGENTS.md`](AGENTS.md)
tells the agent how to activate the pack: which skill runs when, the gate
order, and the safety rules it must not break. Then prompt naturally:

> "Using the trader skills in this repo, check BTCUSDT for a long setup
> and show me the full checklist with numbers."

### Any other AI tool

The contract is simple and tool-agnostic: each `SKILL.md` is plain
Markdown with YAML frontmatter, and each script is a self-contained
Python CLI with `--json` output. If your agent can read files and run
commands, it can run this pack. Point it at `skills/` and the workflow
above.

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
python3 skills/trader-timemachine/timemachine.py BTCUSDT --interval 4h \
    --candles 1000 --direction both

# 6. Paper/testnet order (default). Mainnet needs BINANCE_ENV=mainnet + CONFIRM.
python3 skills/trader-broker/broker.py ping
python3 skills/trader-broker/broker.py order --symbol BTCUSDT --side BUY \
    --quantity 0.001 --price 90000 --stop 87000 --target 94500 --risk-usdt 10
#    ^ prints the full order and refuses until you add --confirm CONFIRM

# 7. Journal it, whatever happened
python3 skills/trader-budget/budget.py add --coin BTCUSDT --direction long \
    --entry 100000 --exit 104500 --leverage 1 --reason "4h breakout close" \
    --risk-usdt 10 --reward-usdt 15 --pnl-usdt 15 \
    --lesson "waited for the close" --confidence 7
python3 skills/trader-budget/budget.py summary --account 1000

# Optional: on-chain smart-money discovery (BSC/Solana, highest risk)
python3 skills/trader-smartmoney/smartmoney.py --chain bsc --show-rejected

# Alerts on closes (cron at 15m/1h/4h boundaries, or --watch 300)
python3 skills/trader-alerts/alerts.py --example > trader/alerts.json  # edit levels first
python3 skills/trader-alerts/alerts.py --config trader/alerts.json
```

## Built for Binance, not ported to it

- **Data:** Spot klines/tickers/depth from `data-api.binance.vision`
  (works where `api.binance.com` returns HTTP 451); futures funding,
  open interest, long/short ratio and mark price from `fapi.binance.com`
  with a `www.binance.com` fallback. No API key for public data.
- **Market structure:** 24/7. No market hours, earnings calendar or PDT
  rule. Candle closes (15m/1h/4h/1d) anchor the workflow; funding settles
  00:00/08:00/16:00 UTC.
- **Symbols:** `BTCUSDT` format. Tick size, step size and `minNotional`
  are always read from `exchangeInfo` — never hardcoded, because Binance
  rejects orders that violate its filters.
- **Instruments:** Spot **and** USDT-M Futures — leverage, isolated/cross
  margin, liquidation price, funding cost, reduce-only algo orders,
  position mode. Default leverage guidance 2x–5x, hard warning above.
- **Costs:** Real fees (0.1% spot maker/taker, less with BNB; futures
  tiers) plus slippage in every backtest and paper trade. A strategy
  that ignores fees is fiction.
- **Crypto-native context:** Funding extremes (crowding veto), open
  interest, top-trader long/short ratio, BTC dominance, Fear & Greed,
  smart-money wallet flows — replacing earnings and sector rotation.

## Safety (non-negotiable)

- 🔑 API keys **only** from environment variables (`.env` is gitignored,
  `.env.example` has placeholders). Keys are never hardcoded or logged.
- 🧪 **Paper/testnet is the default everywhere.** Mainnet orders require
  `BINANCE_ENV=mainnet` *and* `--confirm CONFIRM` per order, with the
  full order (symbol, side, quantity, price, stop, target, risk) shown first.
- 🚫 Start with a **read-only** key. Add trading permission second.
  **Withdrawal permission must never be requested, enabled or used** —
  there is no withdrawal code in this repo.
- 🚦 Rate limits: exponential backoff on 429, **full stop on 418** (IP ban).
- 🌍 Geo-restrictions: HTTP 451 falls back to public-data hosts.
  Binance.US is a separate exchange (different pairs/keys).
- 🎯 Precision: quantity/price rounded to step/tick size from
  `exchangeInfo`; `minNotional` checked before placing; Binance error
  codes explained in plain English.
- ⚠️ Leverage: liquidation price shown next to every futures plan; plans
  where liquidation sits inside/near the stop are refused.

## Honest limitations

- The built-in backtest strategies are **teaching examples, not proven
  edge**: on BTC 4h history they have printed negative expectancy. The
  value of this pack is workflow + guardrails. Backtest your own rules
  before trusting any.
- Signed broker paths (spot/OCO/futures orders) follow current Binance
  API docs (orderList OCO; futures Algo Service) and their refusal logic
  is tested, but **no order has been placed through them yet** — prove
  them on testnet with your own keys before mainnet.
- Liquidation price is an approximation; confirm the exact figure on Binance.
- No websocket streaming; alerts poll on closes (cron or `--watch`).
- trader-smartmoney is discovery only: in live testing the BSC/Solana
  feeds were dominated by stale, fully-exited, high-tax/wash-traded meme
  signals that the filters correctly rejected. Treat any survivor as
  untrusted until it passes the full analyst/entry/exit/risk chain.

## Examples

[`examples/`](examples/) contains dated sample outputs captured from
**real runs against live Binance public data** — no invented numbers,
including a broker order being *refused* without confirmation and a
smart-money feed where 0 of 19 signals passed the filters. Re-run the
commands for current values; markets move.

## Contributing

Issues and PRs welcome — see [CONTRIBUTING.md](CONTRIBUTING.md). The
safety defaults are not negotiable in contributions: paper/testnet
default, typed confirmation for mainnet, no withdrawal endpoints, no
profit guarantees, fees modelled in backtests.

If this pack saved you from one bad trade, consider starring the repo ⭐
and sponsoring its development.

## License

MIT. Inspired by and structurally based on
[Jakeschincariol/day-trader-skill](https://github.com/Jakeschincariol/day-trader-skill) (MIT).
Smart-money endpoint documented by
[binance/binance-skills-hub](https://github.com/binance/binance-skills-hub);
no upstream code copied. Not affiliated with Binance.

---

<div align="center">

**Waiting is a position.** · Built for discipline, not dopamine.

</div>
