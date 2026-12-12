# Reversal from the day's HIGH / LOW - deep test (real index data, 2015 - Nov 2026)

Setup (short side; the long side is the mirror image):
  1. the index is up >= X% from the open at some point (the day high H)
  2. it has pulled back >= P% from H (the rally is failing)
  3. confirmation: CONF
       brk6   5-min close below the lowest low of the last 6 bars
       brk12  ... last 12 bars
       vwap   5-min close below VWAP
       lh     a lower high: after H, a bounce that stays below H, then a close below the bounce's start
  4. entry window WIN: early 10:30-12:30, late 12:30-14:30
  Stop: just above H (+0.1%). Target TGT: vwap / open / half (half the rally back) / none (15:15 exit).
Filters: all / gap_with (the day gapped in the rally's direction) / nervous (VIX >= its 60-day median) / calm.
Each year is judged only by the variant chosen on the years before it (walk-forward).

## By side, all variants pooled

| Index | Side | Trades | Win % | Avg % | Variants positive |
|---|---|---|---|---|---|
| BANKNIFTY | HIGH-fade (short) | 101540 | 47 | -0.062 | 104/768 |
| BANKNIFTY | LOW-fade (long) | 133628 | 49 | -0.021 | 256/768 |
| NIFTY | HIGH-fade (short) | 38688 | 47 | -0.030 | 290/768 |
| NIFTY | LOW-fade (long) | 74448 | 49 | -0.032 | 241/768 |

## Best 15 variants per side (all years; need >= 60 trades)

### HIGH-fade (short)

| Index | Variant | Trades | Win % | Avg % | t | Years + | 2023-26 avg % |
|---|---|---|---|---|---|---|---|
| NIFTY | x0.6-p0.4-brk12-late-half-nervous | 148 | 55 | +0.080 | +1.5 | 5/12 | -0.034 |
| BANKNIFTY | x0.6-p0.4-lh-early-open-calm | 63 | 62 | +0.124 | +1.3 | 8/12 | -0.189 |
| BANKNIFTY | x0.6-p0.4-lh-early-none-calm | 63 | 48 | +0.160 | +1.2 | 8/12 | -0.145 |
| BANKNIFTY | x0.6-p0.4-brk6-early-open-calm | 187 | 62 | +0.059 | +1.2 | 5/12 | -0.018 |
| NIFTY | x0.6-p0.4-brk12-early-open-nervous | 91 | 62 | +0.105 | +1.2 | 7/12 | +0.004 |
| NIFTY | x0.6-p0.4-brk12-late-half-all | 226 | 51 | +0.043 | +1.1 | 8/12 | +0.002 |
| NIFTY | x0.6-p0.4-brk12-early-none-all | 136 | 47 | +0.083 | +1.1 | 7/12 | -0.054 |
| BANKNIFTY | x0.6-p0.4-lh-late-none-calm | 91 | 47 | +0.094 | +1.1 | 8/12 | -0.040 |
| NIFTY | x0.6-p0.2-brk12-late-half-nervous | 194 | 57 | +0.042 | +1.0 | 4/12 | -0.050 |
| NIFTY | x0.6-p0.4-brk12-late-half-gap_with | 80 | 54 | +0.076 | +1.0 | 6/12 | +0.083 |
| NIFTY | x0.6-p0.4-brk12-early-open-all | 136 | 60 | +0.063 | +1.0 | 7/12 | -0.000 |
| NIFTY | x0.6-p0.2-vwap-late-open-gap_with | 80 | 50 | +0.066 | +1.0 | 6/12 | +0.154 |
| NIFTY | x0.6-p0.2-brk12-early-half-gap_with | 62 | 56 | +0.093 | +0.9 | 6/12 | -0.020 |
| NIFTY | x0.6-p0.4-brk12-early-vwap-all | 136 | 48 | +0.069 | +0.9 | 5/12 | -0.069 |
| NIFTY | x0.6-p0.2-brk12-early-vwap-gap_with | 62 | 45 | +0.091 | +0.9 | 6/12 | -0.010 |

### LOW-fade (long)

| Index | Variant | Trades | Win % | Avg % | t | Years + | 2023-26 avg % |
|---|---|---|---|---|---|---|---|
| NIFTY | x1.0-p0.2-brk12-late-vwap-calm | 63 | 73 | +0.093 | +2.2 | 9/12 | +0.028 |
| BANKNIFTY | x0.6-p0.4-brk12-early-vwap-nervous | 285 | 53 | +0.122 | +1.8 | 10/12 | +0.197 |
| BANKNIFTY | x0.6-p0.2-brk12-early-vwap-nervous | 330 | 53 | +0.099 | +1.7 | 10/12 | +0.152 |
| BANKNIFTY | x0.6-p0.4-brk12-early-vwap-gap_with | 125 | 52 | +0.187 | +1.7 | 8/12 | +0.176 |
| BANKNIFTY | x0.6-p0.2-brk12-early-vwap-gap_with | 142 | 49 | +0.159 | +1.6 | 7/12 | +0.147 |
| BANKNIFTY | x0.6-p0.4-brk12-early-none-nervous | 285 | 50 | +0.108 | +1.6 | 10/12 | +0.214 |
| BANKNIFTY | x1.0-p0.4-vwap-late-vwap-calm | 93 | 54 | +0.117 | +1.6 | 6/11 | +0.009 |
| BANKNIFTY | x1.0-p0.4-vwap-late-none-calm | 93 | 54 | +0.117 | +1.6 | 6/11 | +0.009 |
| BANKNIFTY | x0.6-p0.4-brk12-early-vwap-all | 470 | 52 | +0.070 | +1.5 | 8/12 | +0.171 |
| BANKNIFTY | x1.0-p0.4-vwap-late-half-calm | 93 | 62 | +0.089 | +1.5 | 7/11 | -0.044 |
| BANKNIFTY | x1.0-p0.2-vwap-late-vwap-calm | 100 | 52 | +0.099 | +1.4 | 6/11 | +0.047 |
| BANKNIFTY | x1.0-p0.2-vwap-late-none-calm | 100 | 52 | +0.099 | +1.4 | 6/11 | +0.047 |
| BANKNIFTY | x0.6-p0.4-brk12-early-half-gap_with | 125 | 52 | +0.154 | +1.4 | 7/12 | -0.023 |
| BANKNIFTY | x1.0-p0.2-vwap-late-half-calm | 100 | 61 | +0.078 | +1.4 | 8/11 | -0.014 |
| BANKNIFTY | x0.6-p0.2-brk12-early-vwap-all | 564 | 50 | +0.053 | +1.4 | 7/12 | +0.117 |

## Walk-forward (best variant on earlier years, traded next year), total % per year

| Index | Side | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Sum |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BANKNIFTY | HIGH-fade (short) | off | off | off | off | off | off | off | off | off | +0.0 |
| BANKNIFTY | LOW-fade (long) | off | off | off | off | off | off | off | off | off | +0.0 |
| NIFTY | HIGH-fade (short) | off | off | off | +0.2 | -4.3 | off | off | off | off | -4.1 |
| NIFTY | LOW-fade (long) | off | off | off | off | +0.2 | +0.0 | +0.4 | -0.5 | +0.5 | +0.5 |
