# Price-action & trade-structure engine - 3 strategy families (rules fixed before results) - F&O STOCKS as intraday cash (cost 0.08%)

PRICE-ACTION & TRADE-STRUCTURE ENGINE - three strategy families, rules fixed before any result was seen.

**VERDICT: REJECTED.** Before costs the families make +0.01 to +0.04R, about the same as random entries (+0.02R). Intraday cash costs (0.08%) are about 0.17R on these stop sizes, so every family loses after costs (-0.15 to -0.21R). 0 of 24 variants pass in-sample. Per stock, only 4 of 218 were positive in 2015-22 and only 1 (IDEA, +0.02R) stayed positive in 2023-26, which is what chance would give. Nothing promoted.

9,029,487 trades. R = planned loss; all figures AFTER costs.

## 1. Every family x context x entry timeframe x side (structural target)

| Index | Family | Context | Entry TF | Side | Trades | Win % | Avg R | PF | t | Max DD (R) | 2015-22 avg R | 2023-26 avg R | Random 2023-26 | Avg R if 15:15 exit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| STOCKS | A0 | 15m | 5m | short | 991303 | 42 | -0.168 | 0.76 | -127.7 | -166973 | -0.142 | -0.212 | -0.275 | -0.116 |
| STOCKS | A0 | 15m | 5m | long | 917859 | 38 | -0.277 | 0.63 | -176.1 | -254179 | -0.277 | -0.277 | -0.251 | -0.239 |
| STOCKS | A0 | 30m | 5m | short | 672791 | 41 | -0.134 | 0.81 | -81.9 | -90193 | -0.112 | -0.171 | -0.238 | -0.093 |
| STOCKS | A0 | 30m | 5m | long | 629470 | 36 | -0.251 | 0.67 | -150.9 | -158048 | -0.252 | -0.250 | -0.226 | -0.219 |
| STOCKS | A0 | 60m | 5m | short | 470418 | 40 | -0.102 | 0.85 | -50.2 | -48217 | -0.084 | -0.132 | -0.203 | -0.074 |
| STOCKS | A0 | 60m | 5m | long | 443730 | 35 | -0.229 | 0.69 | -114.8 | -101615 | -0.235 | -0.220 | -0.187 | -0.199 |
| STOCKS | A1 | 15m | 5m | short | 518431 | 45 | -0.091 | 0.85 | -54.2 | -47127 | -0.060 | -0.137 | -0.185 | -0.049 |
| STOCKS | A1 | 15m | 5m | long | 467543 | 40 | -0.210 | 0.69 | -112.0 | -98319 | -0.210 | -0.210 | -0.184 | -0.167 |
| STOCKS | A1 | 30m | 5m | short | 395022 | 43 | -0.085 | 0.86 | -42.3 | -33748 | -0.056 | -0.129 | -0.178 | -0.049 |
| STOCKS | A1 | 30m | 5m | long | 361754 | 38 | -0.211 | 0.69 | -100.5 | -76326 | -0.212 | -0.209 | -0.175 | -0.172 |
| STOCKS | A1 | 60m | 5m | short | 314047 | 41 | -0.079 | 0.88 | -33.5 | -24857 | -0.049 | -0.124 | -0.174 | -0.047 |
| STOCKS | A1 | 60m | 5m | long | 291732 | 36 | -0.218 | 0.69 | -83.5 | -63716 | -0.224 | -0.211 | -0.168 | -0.179 |
| STOCKS | B | 15m | 5m | short | 260544 | 46 | -0.100 | 0.82 | -45.2 | -26170 | -0.072 | -0.141 | -0.180 | -0.069 |
| STOCKS | B | 15m | 5m | long | 264408 | 40 | -0.234 | 0.64 | -81.3 | -61824 | -0.240 | -0.226 | -0.177 | -0.209 |
| STOCKS | B | 30m | 5m | short | 151333 | 45 | -0.085 | 0.85 | -27.2 | -12796 | -0.054 | -0.127 | -0.175 | -0.054 |
| STOCKS | B | 30m | 5m | long | 143178 | 39 | -0.222 | 0.66 | -55.7 | -31827 | -0.228 | -0.215 | -0.163 | -0.201 |
| STOCKS | B | 60m | 5m | short | 90711 | 44 | -0.069 | 0.88 | -14.4 | -6268 | -0.035 | -0.115 | -0.175 | -0.043 |
| STOCKS | B | 60m | 5m | long | 77697 | 38 | -0.201 | 0.70 | -46.7 | -15617 | -0.206 | -0.195 | -0.146 | -0.178 |
| STOCKS | C | 15m | 5m | short | 341782 | 45 | -0.152 | 0.77 | -73.5 | -51913 | -0.117 | -0.199 | -0.239 | -0.090 |
| STOCKS | C | 15m | 5m | long | 331909 | 39 | -0.281 | 0.61 | -132.3 | -93197 | -0.276 | -0.287 | -0.238 | -0.244 |
| STOCKS | C | 30m | 5m | short | 255762 | 42 | -0.140 | 0.79 | -42.1 | -35868 | -0.103 | -0.192 | -0.230 | -0.090 |
| STOCKS | C | 30m | 5m | long | 244683 | 37 | -0.281 | 0.62 | -102.3 | -68784 | -0.279 | -0.284 | -0.226 | -0.248 |
| STOCKS | C | 60m | 5m | short | 202443 | 40 | -0.123 | 0.82 | -30.2 | -25000 | -0.084 | -0.179 | -0.224 | -0.086 |
| STOCKS | C | 60m | 5m | long | 190937 | 35 | -0.274 | 0.64 | -86.0 | -52256 | -0.273 | -0.275 | -0.213 | -0.239 |

## 2. Family totals (all contexts, entry TFs, both sides)

| Family | Trades | Win % | Avg R | PF | 2015-22 | 2023-26 | Random 2023-26 | Cost x2: 2023-26 |
|---|---|---|---|---|---|---|---|---|
| A0 | 4125571 | 39 | -0.199 | 0.73 | -0.187 | -0.218 | -0.238 | -0.466 |
| A1 | 2348529 | 41 | -0.147 | 0.78 | -0.131 | -0.169 | -0.178 | -0.367 |
| B | 987871 | 42 | -0.156 | 0.74 | -0.144 | -0.174 | -0.173 | -0.358 |
| C | 1567516 | 40 | -0.209 | 0.70 | -0.188 | -0.237 | -0.230 | -0.485 |

## 3. Breakout-close entry (A0) vs retest entry (A1)

- A0 breakout-close: 4,125,571 trades, avg -0.199R, win 39%, 2023-26 -0.218R.
- A1 retest: 2,348,529 trades (57% of breakouts retested AND confirmed in 60 min), avg -0.147R, win 41%, 2023-26 -0.169R.
- Average risk: A0 0.452% vs A1 0.536% of price (retest stops are wider: the retest low is often below the breakout candle).

## 3b. Before costs (gross avg R) - is there any edge at all?

| Family | 1m entry | 3m entry | 5m entry | Random (gross) |
|---|---|---|---|---|
| A0 | - | - | +0.026 | +0.015 |
| A1 | - | - | +0.038 | +0.025 |
| B | - | - | +0.014 | +0.015 |
| C | - | - | +0.021 | +0.023 |


## 4. Regimes (all families; avg R net, 2023-26 in brackets)

| Family | With 60m trend | Against | 60m neutral | Daily trend with | Daily against | Low VIX | Mid VIX | High VIX |
|---|---|---|---|---|---|---|---|---|
| A0 | -0.197 (-0.216, n=2037000) | -0.201 (-0.219, n=1755953) | -0.198 (-0.219, n=332618) | -0.215 (-0.228, n=2087409) | -0.183 (-0.207, n=1987030) | -0.218 (-0.225, n=1970668) | -0.193 (-0.203, n=1186441) | -0.167 (-0.191, n=968462) |
| A1 | -0.147 (-0.170, n=1179310) | -0.147 (-0.166, n=979726) | -0.145 (-0.173, n=189493) | -0.167 (-0.182, n=1191406) | -0.126 (-0.155, n=1129733) | -0.162 (-0.174, n=1151754) | -0.138 (-0.159, n=668916) | -0.124 (-0.151, n=527859) |
| B | -0.158 (-0.171, n=427329) | -0.155 (-0.175, n=482560) | -0.154 (-0.179, n=77982) | -0.179 (-0.186, n=473481) | -0.135 (-0.162, n=504117) | -0.169 (-0.178, n=501592) | -0.151 (-0.166, n=277372) | -0.134 (-0.146, n=208907) |
| C | -0.214 (-0.239, n=657466) | -0.206 (-0.237, n=779960) | -0.197 (-0.227, n=130090) | -0.237 (-0.252, n=742632) | -0.184 (-0.223, n=808210) | -0.234 (-0.250, n=764844) | -0.196 (-0.214, n=442412) | -0.171 (-0.173, n=360260) |

## 5. Selection on 2015-22 ONLY (24 variants; n >= 100, avg >= +0.05R, t >= 2.5) -> 2023-26

**No variant passed the in-sample bar. Nothing is promoted.**
