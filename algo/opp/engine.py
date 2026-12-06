"""Opportunity-distribution engine (pre-registered in results/opp_prereg.md).

outcomes(o, h, l, c, a, z_eod, A, horizons) -> dict of future-movement measures from bar index a (the reference
bar: reference price = o[a], the first tradable price). Everything uses bars a .. a+H-1 only (the future); the
caller computes conditions from bars < a. Works for 1-minute (index) and 5-minute (stocks) bars: horizons are in
bars."""
import numpy as np

TGT = (0.5, 1.0, 1.5, 2.0)
ADV = (0.25, 0.5)


def first_hit(mask):
    i = int(np.argmax(mask)) if len(mask) else 0
    return i if len(mask) and mask[i] else -1


def passage(ref, h, l, tgt, adv):
    """Long: +tgt before -adv. Returns (outcome +1 / -1 / 0, bars to the event or -1). A bar touching both = -1."""
    up = first_hit(h >= ref + tgt)
    dn = first_hit(l <= ref - adv)
    if dn >= 0 and (up < 0 or dn <= up):
        return -1, dn
    if up >= 0:
        return 1, up
    return 0, -1


def bracket_R(ref, h, l, c_end, tgt, stop):
    """Long bracket: +tgt target / -stop, else mark at c_end. R in units of the stop."""
    k, _ = passage(ref, h, l, tgt, stop)
    return tgt / stop if k == 1 else -1.0 if k == -1 else (c_end - ref) / stop


def outcomes(o, h, l, c, a, z_eod, A, horizons, bar_minutes=1):
    ref = o[a]
    out = {"ref": ref}
    n = len(o)
    for H in horizons:
        z = min(a + H // bar_minutes, z_eod + 1, n)
        hh, ll = h[a:z], l[a:z]
        out[f"mfe{H}"] = hh.max() - ref
        out[f"mae{H}"] = ref - ll.min()
        out[f"ret{H}"] = c[z - 1] - ref
    hh, ll = h[a:z_eod + 1], l[a:z_eod + 1]
    ce = c[z_eod]
    out["reteod"] = ce - ref
    out["mfeeod"], out["maeeod"] = hh.max() - ref, ref - ll.min()
    for t in TGT:
        for d in ADV:
            out[f"L{t}_{d}"] = passage(ref, hh, ll, t * A, d * A)[0]
            out[f"S{t}_{d}"] = passage(-ref, -ll, -hh, t * A, d * A)[0]
        tu, td = first_hit(hh >= ref + t * A), first_hit(ll <= ref - t * A)
        out[f"tup{t}"] = tu * bar_minutes if tu >= 0 else np.nan
        out[f"tdn{t}"] = td * bar_minutes if td >= 0 else np.nan
    out["RL"] = bracket_R(ref, hh, ll, ce, A, .5 * A)
    out["RS"] = bracket_R(-ref, -ll, -hh, -ce, A, .5 * A)
    return out
