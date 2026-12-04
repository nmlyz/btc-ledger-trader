# Strategy

## Goal

Keep the most BTC over 288 fifteen-minute candles of ETH, SOL and RAY
quoted in BTC. The score is the final BTC times one minus the worst
drawdown, so a trade has to earn more than it can cost in drawdown: the bot
only takes a position when the trend is confirmed, exits on a trailing stop,
and never churns.

## Signals (per asset, independent)

- Log closes, with a fast EMA (8 candles, 2 hours) and a slow EMA
  (48 candles, 12 hours) of the log close.
- Momentum: the log return over the last 6 candles (1.5 hours).

## Entry

Buy 33% of total holdings when all of the following hold:

- the fast EMA is above the slow EMA (the 12-hour trend is up);
- the 6-candle momentum is above +2%;
- at least 48 candles of history have been seen (warm-up);
- no position in the asset is already held, no cooldown is running, and
  the step is not within the last 10 steps of the window;
- the estimated BTC balance can cover the buy (a buy the replay would
  reject for insufficient BTC is never sent).

## Exit

Sell the whole position (100%) when either of the following holds:

- the fast EMA falls below the slow EMA (the trend broke);
- the close falls 4% below the highest close since entry (trailing stop).

After a sell the asset cools down for 4 steps before it can be bought again.

## Eligibility trade

If no trade has filled by step 200, the bot buys 20% of the asset with the
best 48-candle return. This guarantees the entry clears the competition's
one-trade bar even in a flat market, at a bounded cost: at most 20% of
holdings exposed for at most the last 88 steps.

## Position and balance tracking

The bot never sees its balance: it reconstructs it from the candle stream
using the replay's own rules, in exact integer arithmetic (pBTC for BTC,
10^-12 units for quantities, 0.3% fee). An order decided on a line fills at
the open of the asset's next candle; if the asset has no candle at the next
step the order was rejected and nothing changed. This tracking is what lets
the bot skip a buy it could not afford instead of sending an order that
would be rejected and misread as a position.

## What it does not do

- No leverage, no shorting: the only way to be out of the market is to hold
  BTC.
- No fitting to the practice window: the parameters (EMA lengths, 2% entry,
  4% trailing stop, 33% size) were chosen for robustness across 39
  three-day windows of real ETH/BTC, SOL/BTC and RAY/BTC data (Nov–Dec
  2026), not for the best score on any single window.
- No randomness, no clock, no network: the same candles always give the
  same answers, byte for byte.

## Backtest summary (local replay of the exact rules)

| window | score (BTC) | final BTC | worst drawdown | trades |
| --- | --- | --- | --- | --- |
| practice (Dec 1–4) | 1.0449 | 1.0657 | 1.95% | 5 |
| Nov 28 – Dec 1 | 0.9976 | 0.9988 | 0.12% | 2 |
| Nov 29 – Dec 2 | 0.9988 | 1.0041 | 0.52% | 2 |
| Nov 30 – Dec 3 | 0.9944 | 1.0029 | 0.85% | 2 |
| Dec 1 – Dec 4 | 0.9899 | 0.9997 | 0.99% | 2 |
| Dec 2 – Dec 4 | 1.0415 | 1.0609 | 1.82% | 5 |

Mean over the six three-asset windows: 1.0112 BTC. For comparison, the
house candle-momentum baseline scores 0.62–0.75 on the same windows.
