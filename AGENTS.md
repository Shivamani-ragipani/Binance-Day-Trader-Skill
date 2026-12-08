# AGENTS.md — activating the Binance Day Trader Skill pack

You are working with a 12-skill Binance day-trading pack. Each skill is in
`skills/<name>/` with a `SKILL.md` (read it before using that skill),
`skill.yaml`, and a Python script. Shared code is in `shared/`.
Python 3.10+, standard library only, no API key needed for public data.

## Workflow (gate order — never skip a gate)

1. `trader-news` — market context (Fear & Greed, dominance, funding extremes)
2. `trader-scanner` — liquid USDT watchlist with trigger levels
3. `trader-analyst` — multi-timeframe bias with numbers (4h/1h/15m)
4. `trader-entry` — closes-only trigger + funding-crowding veto + checklist
5. `trader-exit` — TP1/TP2, breakeven, trailing, invalidation (before entry)
6. `trader-risk` — sizing = risk budget / stop distance; 1.5R gate
7. `trader-budget` — daily/weekly caps; journal every trade
8. `trader-broker` — orders, testnet by default

Context/verification anytime: `trader-whale` (futures positioning),
`trader-smartmoney` (optional on-chain discovery, BSC/Solana),
`trader-alerts` (closes-only alerts), `trader-timemachine` (backtests).

## Non-negotiable rules

- A failure at any gate means NO TRADE. Say so plainly, with reasons.
  Waiting is a position; never invent a setup to fill silence.
- Signals confirm on candle CLOSES, never wicks.
- Paper trading / testnet is the default. Mainnet orders require
  BINANCE_ENV=mainnet AND the user typing CONFIRM for that exact order,
  with symbol, side, quantity, price, stop, target and risk shown first.
- API keys only from environment variables. Never ask for, print, log or
  commit a key or secret. Never enable or use withdrawal permission —
  there is no withdrawal code in this repo and none may be added.
- No profit guarantees, no price predictions stated as fact. Always show
  probabilities, invalidation, and risk in USDT.
- If an endpoint needs a key or is geo-blocked, say so and use the
  public-data fallback. Never pretend a call ran.
- Backtests must model fees + slippage and label small samples
  (n=1 proves nothing).

## Running scripts

```bash
python3 skills/trader-scanner/scan.py --interval 4h
python3 skills/trader-analyst/analyst.py BTCUSDT --json
python3 -m unittest discover -s tests -v
```

Most scripts accept `--json` for structured output.
