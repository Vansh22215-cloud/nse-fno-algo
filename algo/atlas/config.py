"""Config loading for ATLAS v2 (config/atlas/*.yaml). Missing keys raise - nothing silently defaults."""
from functools import lru_cache
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
CFG = ROOT / "config" / "atlas"
DATA = ROOT / "data" / "atlas"            # encrypted in git by the data/** filter
RESULTS = ROOT / "results" / "atlas_v2"   # readable reports (no raw market data)


@lru_cache(None)
def load(name: str) -> dict:
    return yaml.safe_load((CFG / f"{name}.yaml").read_text())
