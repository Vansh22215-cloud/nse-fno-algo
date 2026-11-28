# Option model vs REAL expired-option prices (NSE bhavcopy)

Expiry-day iron condor at the 9:15 open (shorts +-0.6 x expected move, wings 4 strikes out), held to the close, no stop, before charges. 'Model' = Black-Scholes with live VIX (what the back-test uses); 'Real' = the actual opening prices of those 4 contracts.

## NIFTY

| Year | Expiries | Short legs real/model | Credit real | Credit model | Win % real | Avg P&L real (1 lot) | Avg P&L model (1 lot) |
|---|---|---|---|---|---|---|---|
| 2019 | 47 | 0.53 | 12.0 | 28.7 | 77 | -6 | +1,245 |
| 2020 | 53 | 0.59 | 20.5 | 41.0 | 83 | +437 | +1,977 |
| 2021 | 52 | 0.65 | 25.9 | 43.6 | 85 | +1,039 | +2,371 |
| 2022 | 52 | 0.69 | 29.3 | 49.3 | 83 | +896 | +2,393 |
| 2023 | 52 | 0.60 | 18.7 | 35.4 | 75 | +464 | +1,716 |
| 2024 | 52 | 0.77 | 35.9 | 51.0 | 75 | +874 | +2,009 |
| 2025 | 52 | 0.68 | 28.5 | 48.9 | 83 | +525 | +2,058 |
| 2026 | 47 | 0.87 | 38.4 | 54.0 | 72 | -4 | +1,169 |
| all | 407 | 0.69 | 26.1 | 44.1 | 79 | +541 | +1,884 |

## BANKNIFTY

| Year | Expiries | Short legs real/model | Credit real | Credit model | Win % real | Avg P&L real (1 lot) | Avg P&L model (1 lot) |
|---|---|---|---|---|---|---|---|
| 2019 | 52 | 0.71 | 54.9 | 89.7 | 75 | +433 | +1,652 |
| 2020 | 53 | 1.08 | 96.0 | 105.7 | 74 | +1,142 | +1,483 |
| 2021 | 52 | 1.06 | 103.9 | 111.4 | 77 | +1,118 | +1,381 |
| 2022 | 52 | 0.80 | 89.7 | 122.8 | 75 | +751 | +1,912 |
| 2023 | 48 | 0.70 | 62.3 | 100.3 | 69 | -73 | +1,257 |
| 2024 | 44 | 0.77 | 81.2 | 122.6 | 82 | +960 | +2,412 |
| 2025 | 12 | 0.64 | 75.3 | 126.3 | 83 | +2,181 | +3,966 |
| 2026 | 11 | 0.60 | 85.9 | 137.3 | 73 | -800 | +997 |
| all | 324 | 0.84 | 81.5 | 110.1 | 75 | +729 | +1,731 |

