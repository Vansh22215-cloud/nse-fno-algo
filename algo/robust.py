"""Overfitting checks adopted from github.com/krishyaa06/prism-backtest (src/metrics.js), after Bailey & Lopez de Prado:
  psr(r, sr_star)  probability the TRUE per-trade Sharpe beats sr_star, given sample length, skew and fat tails
  dsr(r, trials)   PSR against the Sharpe the LUCKIEST of `trials` no-edge strategies would show by chance.
Use dsr with trials = number of ideas tried in results/research_log.md before calling any new edge real (>= 0.95)."""
import math

import numpy as np
from scipy.special import ndtr, ndtri

EULER = 0.5772156649


def psr(r, sr_star=0.0):
    r = np.asarray(r, float)
    n, s = len(r), r.std(ddof=1) if len(r) > 1 else 0.0
    if n < 3 or s == 0:
        return float("nan")
    sr = r.mean() / s
    d = r - r.mean()
    m2 = (d ** 2).mean()
    skew, kurt = (d ** 3).mean() / m2 ** 1.5, (d ** 4).mean() / m2 ** 2
    den = math.sqrt(max(1e-12, 1 - skew * sr + (kurt - 1) / 4 * sr * sr))
    return float(ndtr((sr - sr_star) * math.sqrt(n - 1) / den))


def expected_max_sharpe(trials, var):
    if trials < 2:
        return 0.0
    return math.sqrt(var) * ((1 - EULER) * ndtri(1 - 1 / trials) + EULER * ndtri(1 - 1 / (trials * math.e)))


def dsr(r, trials, sharpes=None):
    r = np.asarray(r, float)
    var = np.var(sharpes, ddof=1) if sharpes is not None and len(sharpes) > 1 else 1 / max(1, len(r) - 1)
    return psr(r, expected_max_sharpe(trials, var))
