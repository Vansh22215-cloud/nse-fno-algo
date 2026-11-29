"""BULLISH REVERSAL from a demand zone, tested on 4 timeframes (5m, 15m, 60m, day), NIFTY + BANKNIFTY,
real Kite candles 2015 - Nov 2026, costs included (0.025% + 1 point a trade, futures-like).

Exact rules (every step uses only candles already closed - no look-ahead):
 1. DEMAND ZONE   swing: a swing low (lowest low of 3 candles each side) -> zone = low .. low + 0.3 ATR
                  dbr:   drop-base-rally: a small 'base' candle (range <= 0.7 ATR) followed by a strong bullish
                         candle (body >= 1.5 ATR) -> zone = base low .. base body top
                  A zone dies when a candle closes below it. Only the FIRST touch of a zone is traded.
 2. DROP INTO ZONE  a candle's low enters the zone coming from above.
 3. BULLISH REVERSAL within 6 candles: a bullish candle that closes above the previous candle's high
                  (engulfing) or a hammer (lower wick >= 50% of range, close in the top 30%), zone not broken.
                  Reversal level = that candle's high.
 4. PULLBACK / RETEST within 10 candles: price comes back to the reversal level (low <= level + 0.1 ATR)
                  without closing below the zone.
 5. CONTINUATION ENTRY within 5 candles: a close above the retest candle's high -> BUY at that close.
 6. STOP     below the zone: zone low - 0.1 ATR.
 7. TARGET   'swing' = the nearest earlier swing high above the entry (resistance / liquidity), or 2R if none;
             '2R' = twice the risk.  Variant rr: skip trades whose target is < 1.5 x the risk.
 8. EXIT     stop or target; 5m/15m trades close by 15:15 the same day, 60m after 35 candles, day after 20.
 Higher-timeframe filter (multi-timeframe): none / up = the next higher timeframe is in an up-trend
             (5m,15m -> 60-min close above its 50-EMA; 60m -> daily close above 20-EMA; day -> above 50-EMA).
"""
import math
from datetime import time

import numpy as np
import pandas as pd

from .directional import cost_pts
from .research import DATA, RESULTS

TFS = {"5minute": "5m", "15minute": "15m", "60minute": "60m", "day": "day"}
K = 3


def bars(index, tf):
    df = pd.read_parquet(DATA / f"{index}_{tf}.parquet")
    if tf != "day":
        df = df[(df.index.time >= time(9, 15)) & (df.index.time <= time(15, 25))]
    return df.dropna()


def atr(df, n=14):
    pc = df["close"].shift(1)
    tr = pd.concat([df["high"] - df["low"], (df["high"] - pc).abs(), (df["low"] - pc).abs()], axis=1).max(axis=1)
    return tr.rolling(n, min_periods=5).mean()


def htf_up(index, tf, idx):
    """For each bar time in idx: is the higher timeframe in an up-trend (last COMPLETED higher bar)?"""
    if tf in ("5minute", "15minute"):
        h = bars(index, "60minute")
        up = (h["close"] > h["close"].ewm(span=50).mean()).rename("up")
        up.index = up.index + pd.Timedelta(minutes=60)            # known only when the 60-min bar is done
    elif tf == "60minute":
        h = bars(index, "day")
        up = (h["close"] > h["close"].ewm(span=20).mean()).rename("up")
        up.index = up.index + pd.Timedelta(hours=15, minutes=30)
    else:
        h = bars(index, "day")
        up = (h["close"] > h["close"].ewm(span=50).mean()).shift(1).rename("up")
    left = pd.DataFrame({"t": pd.DatetimeIndex(idx)})
    right = pd.DataFrame({"t": pd.DatetimeIndex(up.index), "up": up.to_numpy()}).dropna().sort_values("t")
    right["up"] = right["up"].astype(bool)
    m = pd.merge_asof(left, right, on="t", direction="backward")
    return m["up"].fillna(False).astype(bool).to_numpy()


def scan(index, tf, df=None, up=None):
    df = bars(index, tf) if df is None else df
    df.index.name = "time"
    o, h, l, c = (df[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    a = atr(df).to_numpy(float)
    tt = df.index
    day = np.array([x.date() for x in tt])
    intraday = tf in ("5minute", "15minute")
    hold = {"60minute": 35, "day": 20}.get(tf)
    up = htf_up(index, tf, df.index) if up is None else up
    n = len(c)
    zones = []                       # dicts: lo, hi, kind, born, touched
    swing_highs = []                 # (confirmed_at, price)
    trades = []
    i = K * 2 + 15
    while i < n - 1:
        # --- confirm pivots / zones that became known at bar i
        p = i - K
        if not np.isnan(a[i]):
            if l[p] == l[p - K:p + K + 1].min():
                zones.append(dict(lo=l[p], hi=l[p] + 0.3 * a[i], kind="swing", touched=False))
            if h[p] == h[p - K:p + K + 1].max():
                swing_highs.append((i, h[p]))
            if (c[i] - o[i]) >= 1.5 * a[i] and (h[i - 1] - l[i - 1]) <= 0.7 * a[i]:
                zones.append(dict(lo=l[i - 1], hi=max(o[i - 1], c[i - 1]), kind="dbr", touched=False))
        zones = [z for z in zones if c[i] >= z["lo"]][-12:]
        swing_highs = swing_highs[-30:]
        # --- step 2: fresh drop into a zone
        hit = None
        for z in reversed(zones):
            if not z["touched"] and l[i] <= z["hi"] and l[i - 1] > z["hi"] and c[i] >= z["lo"]:
                z["touched"] = True
                hit = z
                break
        if hit is None or np.isnan(a[i]):
            i += 1
            continue
        A = a[i]
        # --- step 3: reversal candle
        j, rev = i, None
        while j < min(n - 1, i + 6):
            if intraday and day[j] != day[i]:
                break
            if c[j] < hit["lo"]:
                break
            rng = h[j] - l[j]
            engulf = c[j] > o[j] and c[j] > h[j - 1]
            hammer = rng > 0 and (min(o[j], c[j]) - l[j]) >= 0.5 * rng and (c[j] - l[j]) >= 0.7 * rng
            if engulf or hammer:
                rev = j
                break
            j += 1
        if rev is None:
            i += 1
            continue
        level = h[rev]
        # --- step 4: retest of the reversal level
        r, ret = rev + 1, None
        while r < min(n - 1, rev + 11):
            if intraday and day[r] != day[i] or c[r] < hit["lo"]:
                break
            if l[r] <= level + 0.1 * A:
                ret = r
                break
            r += 1
        if ret is None:
            i = rev + 1
            continue
        # --- step 5: continuation entry
        e, entry = ret, None
        while e < min(n - 1, ret + 6):
            if intraday and day[e] != day[i] or c[e] < hit["lo"]:
                break
            if e > ret and c[e] > h[ret]:
                entry = e
                break
            e += 1
        if entry is None:
            i = ret + 1
            continue
        if intraday and tt[entry].time() > time(14, 45):
            i = entry + 1
            continue
        px = c[entry]
        stop = hit["lo"] - 0.1 * A
        risk = px - stop
        if risk <= 0:
            i = entry + 1
            continue
        res = sorted(p for k_, p in swing_highs if k_ <= entry and p > px)
        swing_t = res[0] if res else px + 2 * risk
        for tgt_name, tgt in (("swing", swing_t), ("2R", px + 2 * risk)):
            rr = (tgt - px) / risk
            # --- step 8: exit
            k_, out, why = entry + 1, None, "time"
            last = entry + hold if hold else n - 1
            while k_ < min(n, last + 1):
                if intraday and (day[k_] != day[entry] or tt[k_].time() >= time(15, 15)):
                    out = c[k_ - 1] if day[k_] != day[entry] else c[k_]
                    break
                if l[k_] <= stop:
                    out, why = stop, "stop"
                    break
                if h[k_] >= tgt:
                    out, why = tgt, "target"
                    break
                k_ += 1
            if out is None:
                out = c[min(k_, n - 1)]
            pts = out - px - cost_pts(px)
            for rr_min in (0.0, 1.5):
                if rr < rr_min:
                    continue
                for flt in ("none", "up"):
                    if flt == "up" and not up[entry]:
                        continue
                    for zk in ("swing", "dbr", "any"):
                        if zk != "any" and hit["kind"] != zk:
                            continue
                        trades.append(dict(index=index, tf=TFS[tf], day=tt[entry].date(), year=tt[entry].year,
                                           t_in=tt[entry], variant=f"{TFS[tf]}-{zk}-{tgt_name}-rr{rr_min:g}-htf{flt}",
                                           pts=pts, pct=pts / px * 100, R=pts / risk, rr=rr, why=why,
                                           t_out=tt[min(k_, n - 1)], px_in=px, px_out=out, stop=stop, target=tgt))
        i = entry + 1
    return trades


def tstat(x):
    return x.mean() / (x.std() + 1e-9) * math.sqrt(len(x))


def run():
    rows = []
    for ix in ("NIFTY", "BANKNIFTY"):
        for tf in TFS:
            rows += scan(ix, tf)
            print(ix, tf, len(rows), flush=True)
    t = pd.DataFrame(rows)
    t.to_csv(RESULTS / "demand_trades.csv", index=False)
    L = ["# Bullish reversal from a demand zone - multi-timeframe test (real index data, 2015 - Nov 2026)", "",
         __doc__.split("\n\n", 1)[1], "", "## All variants (each needs >= 40 trades)", "",
         "| Index | Variant | Trades | Win % | Avg R | Avg % | t | Years + | 2023-26 avg % |", "|---|---|---|---|---|---|---|---|---|"]
    rs = []
    for (ix, v), g in t.groupby(["index", "variant"]):
        if len(g) < 40:
            continue
        yp = g.groupby("year")["pct"].sum()
        rec = g[g.year >= 2023]
        rs.append((tstat(g.pct), ix, v, len(g), (g.pct > 0).mean(), g.R.mean(), g.pct.mean(), f"{(yp > 0).sum()}/{len(yp)}",
                   rec.pct.mean() if len(rec) else float("nan")))
    for tt_, ix, v, n_, w, r_, a_, yp, rec in sorted(rs, reverse=True):
        L.append(f"| {ix} | {v} | {n_} | {w * 100:.0f} | {r_:+.2f} | {a_:+.3f} | {tt_:+.1f} | {yp} | {rec:+.3f} |")
    L += ["", "## Walk-forward per index x timeframe (best variant on earlier years; 'off' if t < 2)", "",
          "| Index | TF | " + " | ".join(str(y) for y in range(2018, 2027)) + " | Sum % |", "|---|---|" + "---|" * 10]
    for (ix, tf), g in t.groupby(["index", "tf"]):
        cells, tot = [], 0.0
        for y in range(2018, 2027):
            tr = g[g.year < y]
            best = None
            for v, gv in tr.groupby("variant"):
                if len(gv) >= 30:
                    s = tstat(gv.pct)
                    if best is None or s > best[1]:
                        best = (v, s)
            if not best or best[1] < 2:
                cells.append("off")
                continue
            r = g[(g.year == y) & (g.variant == best[0])].pct.sum()
            tot += r
            cells.append(f"{r:+.1f}")
        L.append(f"| {ix} | {tf} | " + " | ".join(cells) + f" | {tot:+.1f} |")
    (RESULTS / "demand_test.md").write_text("\n".join(L) + "\n")
    return t


if __name__ == "__main__":
    run()
