# Contributing

Educational tool, not financial advice. Contributions must keep the safety
defaults intact:

- Paper/testnet stays the default; mainnet stays behind typed CONFIRM.
- No withdrawal endpoints, ever. Keys only from environment variables.
- No profit guarantees or price predictions stated as fact in docs or output.
- Backtests must model fees + slippage and label small samples.
- Precision/minNotional come from exchangeInfo, never hardcoded values.
- Standard library only unless a dependency is strongly justified.

Run tests before submitting: `python3 -m unittest discover -s tests -v`
Example outputs must come from real runs against live public data, dated.
