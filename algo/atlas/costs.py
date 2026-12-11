"""Config-driven charge stack (config/atlas/charges.yaml). One function per product, all returning rupees for a
round trip or a single order set. Missing config keys raise KeyError - no silent zero costs."""
from __future__ import annotations

from .config import load

PRODUCTS = ("options", "futures", "equity_intraday")
REQUIRED = {"options": ("brokerage_per_order", "stt_sell", "stamp_buy", "exchange"),
            "futures": ("brokerage_per_order", "brokerage_pct_cap", "stt_sell", "stamp_buy", "exchange"),
            "equity_intraday": ("brokerage_per_order", "brokerage_pct_cap", "stt_sell", "stamp_buy", "exchange")}


def _cfg(cfg=None):
    c = cfg or load("charges")
    for k in ("gst", "sebi", "slippage", *PRODUCTS):
        if k not in c:
            raise KeyError(f"charges config lacks '{k}'")
    for p, keys in REQUIRED.items():
        for k in keys:
            if k not in c[p]:
                raise KeyError(f"charges config lacks '{p}.{k}'")
    return c


def charges(product: str, buy_value: float, sell_value: float, orders: int = 2, exch: str = "NSE", cfg=None) -> float:
    """Total statutory + broker charges for buys worth buy_value and sells worth sell_value (rupees)."""
    c = _cfg(cfg)
    p = c[product]
    turnover = buy_value + sell_value
    if "brokerage_pct_cap" in p:                              # min(Rs 20, pct) per order, orders split evenly
        per = turnover / max(orders, 1)
        brk = orders * min(p["brokerage_per_order"], p["brokerage_pct_cap"] * per)
    else:
        brk = p["brokerage_per_order"] * orders
    ex = p["exchange"][exch] * turnover
    sebi = c["sebi"] * turnover
    return brk + p["stt_sell"] * sell_value + ex + sebi + c["gst"] * (brk + ex + sebi) + p["stamp_buy"] * buy_value


def round_trip(product: str, entry: float, exit_: float, qty: float, side: int = 1, exch: str = "NSE",
               slip_mult: float = 1.0, tick: float = 0.05, cfg=None) -> dict:
    """Net P&L of one round trip with slippage (stress via slip_mult). side +1 long, -1 short."""
    c = _cfg(cfg)
    s = c["slippage"]
    if product == "options":
        e, x = entry + side * s["options_ticks"] * tick * slip_mult, exit_ - side * s["options_ticks"] * tick * slip_mult
    else:
        f = s[product] * slip_mult
        e, x = entry * (1 + side * f), exit_ * (1 - side * f)
    gross = side * (x - e) * qty
    buy, sell = (e * qty, x * qty) if side > 0 else (x * qty, e * qty)
    ch = charges(product, buy, sell, 2, exch, c)
    return dict(gross=gross, charges=ch, net=gross - ch, slippage=side * ((exit_ - entry) - (x - e)) * qty)


def contract_note(orders: list[dict], product: str = "options", cfg=None) -> dict:
    """Charges the way the broker's contract note computes them: per order, then summed.
    orders: [{side: 'BUY'|'SELL', qty, price, exch: 'NSE'|'BSE'}]. Stamp duty is rounded to the rupee per order
    (reconciled against a real Zerodha note, 11 Dec 2026); everything else is summed unrounded and rounded once."""
    c = _cfg(cfg)
    p = c[product]
    brk = stt = stamp = ex = sebi = 0.0
    for o in orders:
        v = o["qty"] * o["price"]
        b = p["brokerage_per_order"]
        if "brokerage_pct_cap" in p:
            b = min(b, p["brokerage_pct_cap"] * v)
        brk += b
        ex += p["exchange"][o.get("exch", "NSE")] * v
        sebi += c["sebi"] * v
        if o["side"] == "SELL":
            stt += p["stt_sell"] * v
        else:
            stamp += round(p["stamp_buy"] * v)
    gst = c["gst"] * (brk + ex + sebi)
    parts = dict(brokerage=brk, stt=stt, stamp=stamp, exchange=ex, sebi=sebi, gst=gst)
    parts = {k: round(v, 2) for k, v in parts.items()}
    parts["total"] = round(sum(parts.values()), 2)
    return parts
