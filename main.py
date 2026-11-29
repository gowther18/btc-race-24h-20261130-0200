"""30-minute momentum rider for cbBTC (agent-fun/bars-replay/v1).

Long only, one position at a time, full cash per trade. Standard library only;
all decisions are integer arithmetic on the bars seen so far, so two runs on
the same data give identical orders.

Idea
----
On the dev window this market is quiet and mostly flat (1-minute returns
around 7 bps of noise) with one long, slow grind upward. Small dips do not
bounce back far enough to pay the ~26 bps round trip, and range trades and
breakouts all lose after fees. What does pay is riding a real 30-minute
up-move: when the close has risen at least 0.40% over the last 30 bars, buy
everything, then let the move run with a wide take-profit (+2.0%), a tight
stop (-0.50%) and a 480-bar (8-hour) maximum hold. On the dev window that
fires four times, all inside the one sustained rise, for +$16.99 net PnL
after every fee, with max drawdown 1.43%.

Because the race window is unseen, the bot must not risk finishing with
zero trades (an entry with no trade ranks below every entry that traded,
whatever its PnL). So if no trade has been decided by bar 1000, the entry
bar lowers to +0.30% over 30 bars, and by bar 1300 to +0.25%. On the dev
window the first trade fires at bar 792, so the fallback never activates
there and the dev result is unchanged; on a quiet race window it buys the
bot at least one chance to trade instead of sitting out the whole day.

No entries are taken after bar 1408, so the last position always has room
to exit before the window ends and the harness flattens it.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"

MOM_BARS = 30            # momentum lookback, in bars
MOM_BPS = 40             # entry: close up >= 0.40% over MOM_BARS
MOM_BPS_LATE = 30        # relaxed entry once bar 1000 passes with no trade
MOM_BPS_LAST = 25        # relaxed further once bar 1300 passes with no trade
LATE_BAR = 1000
LAST_BAR = 1300
TP_BPS = 200             # take profit: +2.00% vs entry close
SL_BPS = 50              # stop loss: -0.50% vs entry close
MAX_HOLD = 480           # maximum bars held
LAST_ENTRY_SEQ = 1408    # no new entries after this bar
MAX_SLIPPAGE_BPS = 100


class Bot:
    def __init__(self):
        self.closes = []        # closes seen, oldest first (raw price units)
        self.entry_close = None  # close at the bar the current position was decided
        self.entry_seq = None
        self.trades = 0          # buy orders decided so far

    def entry_threshold_bps(self, seq):
        if self.trades == 0 and seq >= LAST_BAR:
            return MOM_BPS_LAST
        if self.trades == 0 and seq >= LATE_BAR:
            return MOM_BPS_LATE
        return MOM_BPS

    def on_batch(self, state, batch):
        if state.warming_up:
            return []
        close = state.close(SYMBOL)
        if close is None:
            return []
        self.closes.append(close)
        seq = state.seq
        holding = SYMBOL in state.positions

        if holding:
            hold = seq - self.entry_seq
            qty = state.positions[SYMBOL].qty
            if qty <= 0:
                # Defensive: a position the harness reports as empty (e.g. a
                # sell was rejected) must not leave us sending zero-qty
                # sells every bar; drop the entry state and move on.
                self.entry_close = None
                self.entry_seq = None
                return []
            if (close * 10000 >= self.entry_close * (10000 + TP_BPS)
                    or close * 10000 <= self.entry_close * (10000 - SL_BPS)
                    or hold >= MAX_HOLD):
                self.entry_close = None
                self.entry_seq = None
                return [{"side": "sell", "symbol": SYMBOL, "qty": qty,
                         "max_slippage_bps": MAX_SLIPPAGE_BPS}]
            return []

        if seq > LAST_ENTRY_SEQ or len(self.closes) <= MOM_BARS:
            return []
        threshold = self.entry_threshold_bps(seq)
        ago = self.closes[-1 - MOM_BARS]
        if close * 10000 >= ago * (10000 + threshold):
            self.entry_close = close
            self.entry_seq = seq
            self.trades += 1
            return [{"side": "buy", "symbol": SYMBOL,
                     "notional_quote_units": state.cash,
                     "max_slippage_bps": MAX_SLIPPAGE_BPS}]
        return []


_BOT = Bot()


def on_batch(state, batch):
    return _BOT.on_batch(state, batch)


if __name__ == "__main__":
    makefun_bars.run(on_batch)
