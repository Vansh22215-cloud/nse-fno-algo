"""H018 SMC structure engine: swing labels, BOS/CHOCH, no lookahead, trade mechanics."""
import numpy as np
import pandas as pd

from algo.atlas.research import smc


def bars(closes, start="2024-01-02 09:15", spread=1.0):
    c = np.asarray(closes, float)
    idx = pd.date_range(start, periods=len(c), freq="15min")
    o = (np.r_[c[0], c[:-1]] + c) / 2                        # open mid-way: no tied highs between bars
    return pd.DataFrame({"open": o, "high": np.maximum(o, c) + spread, "low": np.minimum(o, c) - spread, "close": c}, idx)


# up-leg, pullback, higher high (BOS up), then a collapse through the last higher low (CHOCH down)
RAW = [100, 102, 104, 106, 108, 110, 107, 104, 102, 105, 109, 113, 117, 114, 111, 108, 104, 99, 95, 92]
PATH = [20000 + 10 * (x - 100) for x in RAW]                  # NIFTY-like levels (risk < 1%)


def test_labels_and_breaks():
    df = bars(PATH, spread=10)
    lab, ev = smc.structure(df, k=2)
    assert list(lab.label) == ["H", "L", "HH"]
    assert list(ev.kind) == ["BOS", "CHOCH"]
    up, down = ev.iloc[0], ev.iloc[1]
    assert up.dir == 1 and up.level == 20110 and up.stop == 20010
    assert down.dir == -1 and down.level == 20010


def test_no_lookahead():
    """Events on a truncated series equal the full-series events up to that bar."""
    df = bars(PATH, spread=10)
    _, full = smc.structure(df, k=2)
    for n in range(8, len(df)):
        _, part = smc.structure(df.iloc[:n], k=2)
        pd.testing.assert_frame_equal(part.reset_index(drop=True), full[full.i < n].reset_index(drop=True),
                                      check_dtype=False)


def test_trade_entry_next_open_and_time_exit():
    df = bars(PATH, spread=10)
    _, ev = smc.structure(df, k=2)
    t = smc.simulate(df, ev, "BOS")
    assert len(t) == 1 and t[0]["side"] == 1
    assert t[0]["entry"] == df.open.iloc[ev.i.iloc[0] + 1]
    # a long that never hits stop/target is flat at the 15:15 open
    up = [20000 + 10 * (x - 100) for x in list(np.linspace(100, 104, 6)) + [103, 102, 101.5, 102, 103, 103.5] + list(np.linspace(104.5, 106, 11))]
    d2 = bars(up, start="2024-01-02 09:45", spread=2)
    _, e2 = smc.structure(d2, k=2)
    t2 = smc.simulate(d2, e2, "BOS")
    assert t2 and t2[-1]["why"] == "time" and t2[-1]["t_out"].time() == smc.EXIT_AT


def test_costs_and_verdict_rules():
    df = bars(PATH, spread=10)
    _, ev = smc.structure(df, k=2)
    p = smc.price(smc.simulate(df, ev, "BOS"), "NIFTY")
    assert (p.cost > 0).all() and np.allclose(p.gross - p.cost, p.net)
    assert smc.verdict(p.assign(net=5000.0), p, np.array([0.0]))[0] == "PARK-INCONCLUSIVE (n < 30)"
    rng = np.random.default_rng(0)
    big = pd.DataFrame({"net": rng.normal(-300, 50, 60), "t_in": pd.date_range("2019-01-01", periods=60, freq="60D")})
    assert smc.verdict(big, big, np.zeros(60))[0] == "KILL"
    good = big.assign(net=rng.normal(800, 50, 60))
    assert smc.verdict(good, good, np.zeros(60))[0] == "KEEP"
