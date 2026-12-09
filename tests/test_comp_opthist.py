"""Option history extractor - SYNTHETIC tape only."""
from algo.comp import opthist
from tests.test_comp import DAY, tape


def test_history_matches_pattern_and_window(tmp_path):
    tape(tmp_path, [("09:20", 25900, 99, 100), ("09:21", 25910, 104, 105), ("09:30", 25950, 120, 121)])
    h = opthist.history(DAY, ["25900CE"], "09:20", "09:25", root=tmp_path / "tape")
    assert len(h) == 2 and list(h.index_ltp) == [25900, 25910] and h.bid.max() == 104
    assert "highest bid 104" in opthist.summary(h)
    assert opthist.history(DAY, ["99999CE"], root=tmp_path / "tape").empty
