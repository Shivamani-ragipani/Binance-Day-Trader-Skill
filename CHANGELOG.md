# Changelog

## 1.2.0 — 2026-12-08
- Optional 12th skill `trader-smartmoney`: clean-room Python client for the
  public Binance Web3 smart-money feed (BSC/Solana, documented by
  binance/binance-skills-hub trading-signal; no upstream code copied).
  Hard filters (active, >=3 wallets, exitRate <50%, age <=120m, no
  high-tax/wash/insider tags), Binance spot liquidity cross-check, every
  rejection explained. Discovery/context only — never a buy call.
- Live review finding: both chain feeds were dominated by stale,
  fully-exited meme signals; 0 passed filters on capture day. The skill's
  value is the filter and the audit trail, not the raw feed.

## 1.1.0 — 2026-12-08
Production-hardening pass after a full audit of the 1.0.0 push:
- Broker: Spot OCO moved to current `POST /api/v3/orderList/oco`
  (legacy `/api/v3/order/oco` is deprecated); futures SL/TP moved to the
  Algo Service `POST /fapi/v1/algoOrder` with `triggerPrice` (conditional
  orders left `/fapi/v1/order` in Dec 2025; old path returns -4120).
- `.env` is now actually loaded (environment variables still win).
- Decimal params formatted without scientific notation.
- Validation: wrong-side targets, TP ordering, leverage bounds,
  zero-rounded quantities, journal fields, alert configs — all refused
  with plain-English errors instead of silently passing.
- Scanner: falling-knife penalty, distance-to-trigger shown + ranked.
- Timemachine: `--direction long|short|both`.
- Alerts: `--watch` polling mode.
- README: real clone URL, honest-limitations section. CI added.

## 1.0.0 — 2026-12-08
Initial release: 11 skills, shared stdlib-only client, 23 tests,
dated live examples.
