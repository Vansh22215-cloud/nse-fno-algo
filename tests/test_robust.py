import numpy as np

from algo.robust import dsr, psr


def test_psr_dsr():
    rng = np.random.default_rng(1)
    edge = rng.normal(0.2, 1, 500)
    noise = rng.normal(0.0, 1, 500)
    assert psr(edge) > 0.99
    assert 0.05 < psr(noise) < 0.95 or psr(noise) <= 0.05
    assert dsr(edge, 100) < psr(edge)            # deflation only lowers it
    assert dsr(rng.normal(0.03, 1, 500), 100) < 0.95
