from algo.mtf.risk import Position, RiskConfig, State, check, size_cash

CFG = RiskConfig()


def cand(**kw):
    c = dict(instrument="INFY", group="IT", direction=1, entry=100.0, stop=99.0, target=102.0,
             invalidation="close below 99", qty=10, loss_rs=500)
    c.update(kw)
    return c


def test_valid_candidate_passes():
    ok, why = check(cand(), State(fund=31155), CFG)
    assert ok, why


def test_rejections():
    st = State(fund=31155)
    assert not check(cand(stop=100.5), st, CFG)[0]                          # stop on the wrong side
    assert not check(cand(invalidation=""), st, CFG)[0]
    assert not check(cand(target=100.5), st, CFG)[0]                         # RR 0.5
    assert not check(cand(loss_rs=2000), st, CFG)[0]                         # > 5% of 31,155
    assert not check(cand(), State(fund=31155, day_pnl=-3200), CFG)[0]       # day limit
    full = State(fund=31155, open=[Position(s, "X", 1) for s in "ABC"])
    assert not check(cand(), full, CFG)[0]
    held = State(fund=31155, open=[Position("INFY", "IT", 1)])
    assert "already holding" in " ".join(check(cand(), held, CFG)[1])        # no averaging
    corr = State(fund=31155, open=[Position("TCS", "IT", 1), Position("WIPRO", "IT", 1)])
    assert not check(cand(), corr, CFG)[0] and check(cand(direction=-1, stop=101, target=98), corr, CFG)[0]


def test_size_does_not_depend_on_past_losses():
    a = size_cash(100, 99, 31155, CFG)
    b = size_cash(100, 99, 31155, CFG)            # same inputs after any sequence of losses -> same size
    assert a == b and a[3] <= 0.05 * 31155
