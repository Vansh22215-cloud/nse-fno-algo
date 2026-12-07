"""Small readable summary of the newest index-option quote snapshot (data/ is encrypted in git) for Claude's own
paper trader: ATM +-5 strikes, both expiries, bid/ask/LTP/OI. -> results/market/options_latest.csv"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]


def main():
    days = sorted((ROOT / "data" / "options" / "quotes").glob("20*"))
    files = sorted(days[-1].glob("q_*.parquet")) if days else []
    if not files:
        return
    q = pd.read_parquet(files[-1])
    q = q[q.snap_id == q.snap_id.max()]
    if "moneyness" in q:
        q = q[pd.to_numeric(q.moneyness, errors="coerce").abs() <= 5]
    cols = [c for c in ["snap_id", "index", "expiry", "strike", "type", "bid", "ask", "mid", "last_price", "oi",
                        "volume", "centre_spot", "lot"] if c in q]
    out = ROOT / "results" / "market"
    out.mkdir(parents=True, exist_ok=True)
    q[cols].sort_values([c for c in ["index", "expiry", "type", "strike"] if c in cols]).to_csv(
        out / "options_latest.csv", index=False)


if __name__ == "__main__":
    main()
