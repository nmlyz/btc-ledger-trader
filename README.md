# btc-ledger-trader

[![make.fun · u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/nmlyz/btc-ledger-trader/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/nmlyz/btc-ledger-trader/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

A trading bot that starts with 1 BTC of paper money and trades ETH, SOL and RAY against BTC on 15-minute candles. It buys 33% of total holdings when the fast EMA (8 candles) is above the slow EMA (48 candles) and the last 6 candles rose more than 2%, sells the whole position when the trend breaks or the close falls 4% under its peak since entry, and tracks its own balance with the replay's exact integer arithmetic so it never sends an order the replay would reject. See STRATEGY.md for the full write-up and backtest numbers.

## Run it

```sh
python3 main.py < candles.ndjson
```

One candle JSON object per line on stdin, one decision JSON object per line on stdout. Standard library only, no network, deterministic.

---

<sub>Entered on [make.fun](https://make.fun/?ref=23ae7fx0&utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)</sub>
