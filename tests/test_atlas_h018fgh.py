"""H018f/g/h: identical rules per timeframe, same entry cut-off, causal entries, one trade at a time."""
from datetime import time

import pandas as pd

from algo.atlas.features import smc_structure as S
from algo.atlas.research import h018fgh as F
from test_smc_structure import _m1


def test_same_entry_cutoff_on_every_timeframe():
    assert [F.last_stamp(tf) for tf in (1, 5, 15)] == [time(14, 29), time(14, 25), time(14, 15)]


def test_entries_are_causal_and_non_overlapping():
    m1 = _m1(20, seed=8)
    mtf = S.build_mtf(S.Params(), m1=m1)
    b1, s1 = mtf[1]
    seen = 0
    for tf in (1, 5, 15):
        P = F.Path1(b1, s1, mtf[tf][1], tf)
        for form, sigs in F.setups(mtf, tf).items():
            tr = F.run_tf(P, sigs, mtf[tf][0], tf)
            seen += len(tr)
            for a, b in zip(tr, tr[1:]):
                assert b["t_in"] >= a["t_out"]                                   # one open trade at a time
            for t in tr:
                assert t["t_in"] >= t["t_sig"] + pd.Timedelta(minutes=tf)       # only after the signal bar ENDS
                assert t["t_in"].time() <= time(14, 30) and t["tf"] == tf
                if t["why"] == "opposite":                                       # exit on the SETUP timeframe's event
                    ends = S.bar_end(mtf[tf][1].index, tf)
                    assert (ends == t["t_out"]).any()                                  # exit exactly at that bar end
    assert seen > 0
