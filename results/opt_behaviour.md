# Real option behaviour - DESCRIPTIVE ONLY (5 sessions; no inference) (algo/optlab/intraday.py)

Forward F reconstructed by put-call parity from the captured prices; IV inverted from real 1-min closes (Black-76, trading-time clock). Straddle = CE + PE at the strike nearest F at the observation time; later values use the SAME strike. P&L per lot net of charges and slippage max(Rs .5, .5%) per fill.

## 1. ATM implied volatility through each session (nearest expiry; % annualised; real prices)

| Index | Session | Expiry | IV 09:30 | 11:00 | 13:30 | 15:00 | F move open->15:15 | session range (F) | put-call skew (~1% OTM put IV - call IV), median |
|---|---|---|---|---|---|---|---|---|---|
| BANKNIFTY | 2026-11-30 | 2026-12-29 | 16.5 | 16.1 | 16.3 | 16.3 | +177 | 446 | +0.5 |
| BANKNIFTY | 2026-12-01 | 2026-12-29 | 16.1 | 16.2 | 16.1 | 16.2 | -173 | 542 | +0.3 |
| BANKNIFTY | 2026-12-02 | 2026-12-29 | 16.3 | 16.5 | 16.3 | 16.3 | +64 | 512 | +0.3 |
| BANKNIFTY | 2026-12-03 | 2026-12-29 | 16.0 | 16.4 | 16.6 | 16.6 | -553 | 853 | +0.3 |
| BANKNIFTY | 2026-12-04 | 2026-12-29 | 16.8 | 16.7 | 16.7 | 16.6 | +1,171 | 1,642 | +0.6 |
| NIFTY | 2026-11-30 | 2026-12-01 | 13.4 | 13.1 | 13.9 | 15.4 | +149 | 237 | +0.3 |
| NIFTY | 2026-12-01 | 2026-12-01 | 12.6 | 11.2 | 11.5 | 15.7 | -81 | 213 | -1.5 |
| NIFTY | 2026-12-02 | 2026-12-08 | 14.9 | 15.2 | 15.0 | 15.3 | -29 | 126 | +0.1 |
| NIFTY | 2026-12-03 | 2026-12-08 | 13.2 | 14.4 | 15.0 | 15.3 | -125 | 295 | +0.3 |
| NIFTY | 2026-12-04 | 2026-12-08 | 15.9 | 14.8 | 14.6 | 14.7 | +93 | 311 | +1.1 |

## 2. IV vs movement (15-minute changes, all captured minutes, nearest expiry)

- BANKNIFTY: corr(dIV, dF) = -0.56 (negative = IV rises when the index falls); corr(dIV, |dF|) = -0.14; n = 335 (overlapping, 5 sessions).
- NIFTY: corr(dIV, dF) = -0.12 (negative = IV rises when the index falls); corr(dIV, |dF|) = +0.06; n = 335 (overlapping, 5 sessions).

## 3. Expiry day (IV crush / decay)

- NIFTY expiry 2026-12-01: ATM straddle 161.8 at the first observation -> 45.0 at the last; ATM IV 12.6% -> 17.2%.

## 4. ATM straddle (nearest expiry) bought at each 15-min observation: REAL P&L per lot

| Index | Horizon | n obs | sessions | Avg gross | Avg net | Win (net) | straddle / realised |move| (median) |
|---|---|---|---|---|---|---|---|
| BANKNIFTY | 30 | 105 | 5 | +5 | -955 | 9% | 32.2x |
| BANKNIFTY | 60 | 100 | 5 | -14 | -974 | 12% | 18.5x |
| BANKNIFTY | eod | 105 | 5 | -675 | -1,630 | 3% | 14.0x |
| NIFTY | 30 | 105 | 5 | -47 | -380 | 20% | 10.1x |
| NIFTY | 60 | 100 | 5 | -101 | -435 | 21% | 6.5x |
| NIFTY | eod | 105 | 5 | -1,054 | -1,384 | 18% | 6.2x |

## 5. Opportunity-study volatility conditions on the captured sessions (COUNTS ONLY - no inference)

rv = forward's last-30-min range / median spot 30-min range at that time over the last 20 sessions before 30 Nov.

| Index | Condition | n obs | sessions | Avg net, hold 60 min | Avg net, hold to 15:15 |
|---|---|---|---|---|---|
| BANKNIFTY | all | 100 | 5 | -988 | -1,673 |
| BANKNIFTY | quiet last 30 min (rv < .6) | 17 | 5 | -1,180 | -1,456 |
| BANKNIFTY | rv >= .6 | 88 | 5 | -932 | -1,664 |
| BANKNIFTY | large fall from open (< -1 ATR) | 0 | 0 | +nan | +nan |
| BANKNIFTY | 09:30-10:30 | 25 | 5 | -487 | -1,250 |
| BANKNIFTY | 13:00-14:30 | 35 | 5 | -1,354 | -1,506 |
| NIFTY | all | 100 | 5 | -482 | -1,330 |
| NIFTY | quiet last 30 min (rv < .6) | 14 | 4 | -298 | -801 |
| NIFTY | rv >= .6 | 91 | 5 | -455 | -1,473 |
| NIFTY | large fall from open (< -1 ATR) | 0 | 0 | +nan | +nan |
| NIFTY | 09:30-10:30 | 25 | 5 | -221 | -2,492 |
| NIFTY | 13:00-14:30 | 35 | 5 | -525 | -513 |

Previous-day narrow-range condition: the 5 captured sessions give at most 5 day-level observations per index - tested instead on 2019-26 real EOD prices (results/opt_eod.md).

## 6. Session types (nearest-expiry straddle bought 09:30, sold 15:15, net per lot)

- BANKNIFTY 2026-11-30: sideways (F range 446, net move +177, ATR 1,296); straddle 09:30->15:15 net -2,534
- BANKNIFTY 2026-12-01: sideways (F range 542, net move -173, ATR 1,296); straddle 09:30->15:15 net -3,144
- BANKNIFTY 2026-12-02: sideways (F range 512, net move +64, ATR 1,296); straddle 09:30->15:15 net -2,248
- BANKNIFTY 2026-12-03: directional (F range 853, net move -553, ATR 1,296); straddle 09:30->15:15 net -100
- BANKNIFTY 2026-12-04: directional (F range 1,642, net move +1,171, ATR 1,296); straddle 09:30->15:15 net +4,147
- NIFTY 2026-11-30: directional (F range 237, net move +149, ATR 386); straddle 09:30->15:15 net -971
- NIFTY 2026-12-01: sideways (F range 213, net move -81, ATR 386); straddle 09:30->15:15 net -4,262
- NIFTY 2026-12-02: sideways (F range 126, net move -29, ATR 386); straddle 09:30->15:15 net -2,644
- NIFTY 2026-12-03: reversal / two-way (F range 295, net move -125, ATR 386); straddle 09:30->15:15 net +421
- NIFTY 2026-12-04: reversal / two-way (F range 311, net move +93, ATR 386); straddle 09:30->15:15 net -4,797
