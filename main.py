# BTC Ledger trading bot (agent-fun/btc-ledger/v1).
#
# Reads one 15-minute candle per line on stdin (JSON, prices in pBTC per
# whole unit, quoted in BTC) and answers each line with one decision line:
# {"action":"hold"} | {"action":"buy","pct":N} | {"action":"sell","pct":N}.
# Standard library only, no network, no clock, no randomness: two runs on
# the same candles give byte-identical answers.
#
# How it decides (see STRATEGY.md for the full write-up):
#   - Per asset it tracks the log closes, a fast (8-candle) and a slow
#     (48-candle) EMA of them, and its own position, estimated BTC balance
#     and pending orders, mirroring the replay's exact integer arithmetic.
#   - It buys 33% of total holdings when the fast EMA is above the slow EMA
#     and the last 6 candles rose more than 2%.
#   - It sells the whole position when the fast EMA falls below the slow EMA
#     or the close drops 4% under the peak since entry.
#   - If no trade has filled by step 200 it buys 20% of the asset with the
#     best 48-candle return, so the entry always clears the one-trade bar.
#   - A buy is never sent when the estimated BTC balance cannot cover it, so
#     an order the replay would reject is never issued.
#
# The protocol (agent-fun/btc-ledger/v1), one JSON object per line each way:
#   - In: {"asset":"ETH","t":<close, ms>,"open":"...","high":"...","low":"...",
#     "close":"...","volume":"0"}; prices are decimal integer strings in pBTC.
#     One line per asset per 15-minute step, in the order ETH, SOL, RAY.
#   - Out: exactly one decision per input line, before the next line is sent.
#     Any answer that is not a well-formed decision counts as a hold.
#   - Read lines until end of input, then exit. A line it cannot read is
#     answered with a hold, so it stays in lockstep whatever comes.

import json
import math
import sys

STEP_MS = 15 * 60_000
PBTC = 10 ** 12
FEE_BPS = 30
BPS = 10000
HOLD = {"action": "hold"}


def _after_fee(x):
    """Amount left after the 30 bps fee, in the same integer units."""
    return (x * (BPS - FEE_BPS)) // BPS


def _value(qty, price):
    """Value in pBTC of qty (1e-12 units) at price (pBTC per whole unit)."""
    return (qty * price) // PBTC


class LedgerBot:
    FAST = 8
    SLOW = 48
    MOM_N = 6
    ENTRY_THR = 0.02
    TRAIL = 0.04
    BUY_PCT = 33
    COOLDOWN = 4
    WARMUP = 48
    TOTAL_STEPS = 288
    NO_BUY_LAST = 10
    GUARANTEE_STEP = 200
    GUARANTEE_PCT = 20

    def __init__(self):
        self.st = {}          # asset -> per-asset state
        self.step = 0
        self.last_t = None
        self.btc = PBTC       # estimated BTC balance (pBTC)
        self.qty = {}         # asset -> estimated quantity (1e-12 units)
        self.latest = {}      # asset -> latest close (pBTC)
        self.filled_trades = 0
        self.guarantee_done = False

    def _state(self, asset):
        s = self.st.get(asset)
        if s is None:
            s = {"closes": [], "ema_f": None, "ema_s": None, "held": False,
                 "pend": None, "peak": 0.0, "cool": 0}
            self.st[asset] = s
            self.qty.setdefault(asset, 0)
        return s

    def _equity(self):
        e = self.btc
        for a, q in self.qty.items():
            if q > 0:
                e += _value(q, self.latest[a])
        return e

    def _can_buy(self, pct):
        want = (self._equity() * pct) // 100
        waiting = 0
        for st in self.st.values():
            if st["pend"] is not None and st["pend"][0] == "buy":
                waiting += st["pend"][2]
        return want <= self.btc - waiting

    def _fill_pending(self, asset, t, open_):
        """Apply this asset's pending order if its fill step has arrived.
        An order fills at the open of the asset's next candle; if the asset
        has no candle at the next step the order was rejected."""
        s = self.st[asset]
        pend = s["pend"]
        if pend is None:
            return
        side, pt, amount = pend
        if t != pt + STEP_MS:
            s["pend"] = None
            return
        if side == "buy":
            q = (_after_fee(amount) * PBTC) // open_
            if q > 0:
                self.btc -= amount
                self.qty[asset] += q
                self.filled_trades += 1
                s["held"] = True
                s["peak"] = math.log(self.latest[asset])
            else:
                s["held"] = False
        else:
            gross = _value(amount, open_)
            self.btc += _after_fee(gross)
            self.qty[asset] -= amount
            self.filled_trades += 1
            s["held"] = False
        s["pend"] = None

    def decide(self, line):
        try:
            c = json.loads(line)
        except Exception:
            return HOLD
        if not isinstance(c, dict):
            return HOLD
        asset, t = c.get("asset"), c.get("t")
        if not isinstance(asset, str) or type(t) is not int:
            return HOLD
        try:
            o, k = int(c["open"]), int(c["close"])
        except Exception:
            return HOLD
        if o <= 0 or k <= 0:
            return HOLD
        if self.last_t is None or t != self.last_t:
            if self.last_t is not None and t > self.last_t:
                self.step += 1
            self.last_t = t
        s = self._state(asset)
        self.latest[asset] = k
        self._fill_pending(asset, t, o)
        lc = math.log(k)
        s["closes"].append(lc)
        af = 2.0 / (self.FAST + 1)
        as_ = 2.0 / (self.SLOW + 1)
        s["ema_f"] = lc if s["ema_f"] is None else af * lc + (1 - af) * s["ema_f"]
        s["ema_s"] = lc if s["ema_s"] is None else as_ * lc + (1 - as_) * s["ema_s"]
        if s["cool"] > 0:
            s["cool"] -= 1
        closes = s["closes"]
        n = len(closes)
        if n <= self.WARMUP:
            return HOLD
        # --- exit ---
        if s["held"]:
            if lc > s["peak"]:
                s["peak"] = lc
            if s["ema_f"] < s["ema_s"] or lc < s["peak"] - math.log1p(self.TRAIL):
                q = self.qty[asset]
                if q <= 0:
                    s["held"] = False
                    return HOLD
                s["pend"] = ("sell", t, q)
                s["cool"] = self.COOLDOWN
                return {"action": "sell", "pct": 100}
            return HOLD
        # --- entry ---
        if s["cool"] > 0 or self.step >= self.TOTAL_STEPS - self.NO_BUY_LAST:
            return HOLD
        # Guarantee: no filled trade yet by step 200 -> buy 20% of the
        # asset with the best 48-candle return, so the entry always clears
        # the competition's one-trade bar.
        if not self.guarantee_done and self.filled_trades == 0 and self.step >= self.GUARANTEE_STEP:
            best, best_ret = None, None
            for a, st in self.st.items():
                cs = st["closes"]
                if len(cs) > 48:
                    r = cs[-1] - cs[-1 - 48]
                    if best_ret is None or r > best_ret:
                        best, best_ret = a, r
            if asset == best and best is not None:
                if self._can_buy(self.GUARANTEE_PCT):
                    self.guarantee_done = True
                    s["pend"] = ("buy", t, (self._equity() * self.GUARANTEE_PCT) // 100)
                    return {"action": "buy", "pct": self.GUARANTEE_PCT}
            return HOLD
        mom = closes[-1] - closes[-1 - self.MOM_N] if n > self.MOM_N else 0.0
        if s["ema_f"] > s["ema_s"] and mom > self.ENTRY_THR:
            if self._can_buy(self.BUY_PCT):
                s["pend"] = ("buy", t, (self._equity() * self.BUY_PCT) // 100)
                return {"action": "buy", "pct": self.BUY_PCT}
        return HOLD


def main():
    """Answer every line on stdin with one decision line on stdout, flushed
    at once, until end of input."""
    bot = LedgerBot()
    src = sys.stdin.buffer
    out = sys.stdout
    while True:
        raw = src.readline()
        if not raw:
            return
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        out.write(json.dumps(bot.decide(line), separators=(",", ":")) + "\n")
        out.flush()


main()
