# External project 19: atrybyme/Open-Interest-NSE-Live-Analysis - does NIFTY settle at MAX PAIN?

External project 19 - github.com/atrybyme/Open-Interest-NSE-Live-Analysis (max_pain.py, PCR plots): the claim
behind max-pain tools is that the index is pulled towards the MAX-PAIN strike (where option buyers' expiry value is
smallest) by expiry. Tested on REAL NSE open interest: for every NIFTY weekly expiry 2019 - Nov 2026, max pain from the
bhavcopy OI of the day BEFORE expiry (that expiry's strikes), then:
  - is the expiry close nearer max pain than a no-information guess (the previous close)?
  - does the side of max pain (above/below the previous close) call the expiry-day direction?
  - PCR (put OI / call OI) of that expiry the day before vs the expiry-day move.
  python -m algo.ext_maxpain -> results/ext_maxpain.md (downloads ~420 NSE bhavcopy files once, to data/bhav_oi/)

407 weekly expiries 2019 - Nov 2026 (real NSE OI).

| Test | Result |
|---|---|
| Median distance of the expiry close from max pain | 111 pts |
| Median distance of the expiry close from the PREVIOUS close (no information) | 96 pts |
| Expiries where max pain was the nearer guess | 39% |
| Max pain >= 0.3% away: expiry-day move went TOWARDS it | 43% of 169 (z -1.9; 50% = coin) |
| Avg move towards max pain on those days | -24.5 pts |
| 2019-22 / 2023-26 hit rate | 42% / 44% |
| PCR low third (< 0.74) - avg expiry-day move | -47.6 pts |
| PCR middle third | +11.8 pts |
| PCR high third (>= 1.06) - avg expiry-day move | +24.1 pts |

PCR looked predictive (high-third vs low-third expiry-day move: t +3.6) but it is the recent trend in disguise (PCR vs
prior 5-day move: correlation 0.55; with the trend in the regression PCR drops to t +0.7). As a trade (buy the ATM
CE on high-PCR / PE on low-PCR expiries at 09:20, sell 15:15, model prices, full costs): 272 trades +Rs 26.5k, t +0.31,
2023-26 -Rs 10.5k.

## Verdict: REJECT
Max pain does not pull NIFTY: the previous close is the better guess (61% of expiries) and the move went TOWARDS max pain
only 43% of the time (z -1.9, if anything away). PCR adds nothing tradable beyond trend, which our trend strategy
already uses.
