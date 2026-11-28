from datetime import date

import pandas as pd

from algo import kite


def test_extract_token_from_url_or_bare():
    assert kite.extract_token("https://127.0.0.1/?action=login&type=login&status=success&request_token=abc123") == "abc123"
    assert kite.extract_token("  abc123 \n") == "abc123"


def test_checksum_is_sha256_of_key_token_secret():
    import hashlib
    assert kite.checksum("k", "t", "s") == hashlib.sha256(b"kts").hexdigest()


def test_candles_are_fetched_in_chunks_and_deduplicated(monkeypatch):
    calls = []

    def fake_get(self, path, params):
        calls.append(params)
        return {"candles": [[params["from"][:10] + "T09:15:00+0530", 1, 2, 0.5, 1.5, 10],
                            [params["from"][:10] + "T09:15:00+0530", 1, 2, 0.5, 1.5, 10]]}

    monkeypatch.setattr(kite.Kite, "_get", fake_get)
    k = kite.Kite("tok", api_key="key")
    df = k.candles(256265, "minute", date(2024, 1, 1), date(2024, 6, 30))
    assert len(calls) == 4                      # 182 days in 60-day chunks
    assert df.index.is_unique and list(df.columns) == ["open", "high", "low", "close", "volume"]
    assert isinstance(df.index, pd.DatetimeIndex) and df.index.tz is None
