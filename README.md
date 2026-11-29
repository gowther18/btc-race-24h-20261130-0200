# 30-Minute Momentum Rider — cbBTC

Entry for [btc-race-24h-20261130-0200](https://make.fun/bounty/btc-race-24h-20261130-0200)
(Race a BTC trading bot live for 24 hours, $100 pool, free entry).

## Strategy

Long-only 30-minute momentum rider on cbBTC 1-minute bars, full cash per
trade, one position at a time (`main.py`, Python 3.13, standard library only;
the wire protocol is spoken by the kit's vendored `vendor/makefun_bars.py`).

- **Entry:** close up at least **+0.40% over the last 30 bars** → buy all cash.
- **Exit:** take-profit **+2.00%** vs entry close, stop-loss **−0.50%**, or a
  **480-bar (8-hour)** maximum hold, whichever comes first.
- **Late-window fallback:** if no trade has been decided by bar 1000 the
  entry bar relaxes to +0.30%, and by bar 1300 to +0.25%, so a quiet race
  window still sees at least one trade (an entry with zero trades ranks below
  every entry that traded). On the dev window the first trade fires at bar
  792, so the fallback never activates there.
- **No entries after bar 1408.**

## Why this shape

The dev window (24h of cbBTC 1-minute bars, 2026-11-28→29) is quiet and
mostly flat — 1-minute returns around 7 bps of noise, drift only +0.15% —
with one long, slow grind upward. Tested locally against the kit's exact
fill model (validated: my replay reproduces the kit's own buy-and-hold
grade of −$2.77 to the cent):

| strategy | dev net PnL |
|---|---|
| buy-and-hold | −$2.77 |
| house momentum / ema-cross / rsi-bollinger / adx-momentum | −$3.26 / −$86.30 / −$48.08 / −$22.29 |
| dip-bounce scalper (prior winning family) | −$15 to −$29 |
| Donchian breakout / range mean-reversion | −$17 to −$80 / −$30 to −$52 |
| **this bot: 30m momentum rider** | **+$16.99** |

The bot fires 4 round trips on dev, all inside the one sustained rise
(bars 792–1295), max drawdown 1.43%, and two independent protocol runs
produce byte-identical replies. The +$17 sits on a broad plateau: 25–45 bar
lookbacks × 0.38–0.42% thresholds × 1.8–2.2% take-profits all stay positive.

## Files

- `main.py` — the bot
- `vendor/makefun_bars.py` — the kit's protocol shim, byte-for-byte
- `LICENSE` — MIT
