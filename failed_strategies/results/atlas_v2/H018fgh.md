# H018f / H018g / H018h - identical standalone SMC rules on 1m, 5m, 15m (results)

Pre-registration: H018_smc_structure_prereg.md (H018f-h addendum, frozen before any H018 result).
Development 2019 - Jun 2026 (halves 2019-22 / 2023-26), lockbox Jul 2026+. Execution path: index 1m, stocks 5m.
ACTUAL prices: stocks cash MIS, index futures-equivalent (spot as futures). SEMI-SYNTHETIC: index options (capped at PARK).
Research only - no live signal.

## Cash MIS stocks (actual prices)

| Timeframe | Form | Verdict (confidence) | n dev | Net Rs/trade (95% CI) | Net % notional | Gross Rs/trade (CI) | Cost drag | Win % | Avg win / loss Rs | Avg win / loss R | Max DD | 2019-22 | 2023-26 | Stress | ±20% N=2/N=4/k=0.8/k=1.2 | vs random direction (CI) | Lockbox n / Rs |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| H018g (5m) | BOS continuation | **KILL** (high) | 166069 | -31 (-31..-30) | -0.151% | +3 (+2..+4) | 70% | 31% | +116 / -99 | +1.73 / -0.73 | +5,051,808 | -31 | -31 | -54 | -32/-30/-31/-31 | +1 (+1..+2) | 10148 / -30 |
| H018h (15m) | BOS continuation | **KILL** (high) | 51443 | -30 (-32..-29) | -0.148% | +4 (+2..+5) | 50% | 35% | +156 / -133 | +1.42 / -0.74 | +1,536,641 | -28 | -33 | -53 | -30/-30/-30/-31 | +1 (-1..+2) | 3251 / -30 |
| H018g (5m) | CHOCH follow-through | **KILL** (high) | 248852 | -29 (-30..-28) | -0.143% | +5 (+4..+5) | 56% | 33% | +145 / -116 | +1.20 / -0.54 | +7,149,781 | -28 | -30 | -52 | -30/-28/-29/-29 | +3 (+2..+4) | 17879 / -29 |
| H018h (15m) | CHOCH follow-through | **KILL** (high) | 43698 | -27 (-29..-25) | -0.133% | +7 (+5..+8) | 50% | 37% | +139 / -128 | +0.84 / -0.46 | +1,162,206 | -24 | -29 | -50 | -26/-28/-27/-28 | +5 (+4..+7) | 3534 / -25 |

## Index futures-equivalent (actual index prices)

| Timeframe | Form | Verdict (confidence) | n dev | Net Rs/trade (95% CI) | Net % notional | Gross Rs/trade (CI) | Cost drag | Win % | Avg win / loss Rs | Avg win / loss R | Max DD | 2019-22 | 2023-26 | Stress | ±20% N=2/N=4/k=0.8/k=1.2 | vs random direction (CI) | Lockbox n / Rs |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| H018f (1m) | BOS continuation | **KILL** (high) | 10860 | -1,010 (-1,035..-985) | -0.081% | -15 (-40..+9) | 212% | 19% | +1,099 / -1,502 | +1.95 / -0.47 | +10,964,635 | -769 | -1,202 | -1,632 | -1,009/-999/-1,010/-1,007 | -20 (-48..+8) | 812 / -1,098 |
| H018g (5m) | BOS continuation | **KILL** (high) | 2144 | -971 (-1,102..-839) | -0.077% | +26 (-105..+159) | 88% | 28% | +2,869 / -2,498 | +1.74 / -0.70 | +2,081,487 | -716 | -1,171 | -1,595 | -1,051/-1,031/-967/-979 | +38 (-108..+186) | 125 / -1,505 |
| H018h (15m) | BOS continuation | **KILL** (high) | 657 | -985 (-1,351..-618) | -0.068% | +17 (-347..+387) | 54% | 35% | +4,208 / -3,820 | +1.39 / -0.75 | +675,879 | -229 | -1,590 | -1,612 | -1,016/-1,050/-980/-1,079 | -121 (-513..+268) | 43 / -1,729 |
| H018f (1m) | CHOCH follow-through | **KILL** (high) | 23461 | -1,076 (-1,102..-1,048) | -0.089% | -96 (-122..-68) | 137% | 22% | +2,070 / -1,955 | +1.55 / -0.50 | +25,236,033 | -866 | -1,266 | -1,689 | -1,067/-1,086/-1,073/-1,075 | -67 (-96..-36) | 1683 / -1,111 |
| H018g (5m) | CHOCH follow-through | **KILL** (high) | 4202 | -866 (-1,008..-717) | -0.068% | +125 (-16..+275) | 55% | 32% | +4,482 / -3,397 | +1.15 / -0.53 | +3,638,015 | -641 | -1,059 | -1,486 | -981/-787/-860/-870 | +105 (-48..+264) | 299 / -625 |
| H018h (15m) | CHOCH follow-through | **KILL** (high) | 1280 | -586 (-923..-257) | -0.041% | +422 (+87..+749) | 42% | 41% | +4,712 / -4,341 | +0.73 / -0.43 | +810,510 | -274 | -810 | -1,217 | -721/-657/-593/-563 | +302 (-44..+647) | 120 / -739 |

## Index 1-ITM options (SEMI-SYNTHETIC)

| Timeframe | Form | Verdict (confidence) | n dev | Net Rs/trade (95% CI) | Net % notional | Gross Rs/trade (CI) | Cost drag | Win % | Avg win / loss Rs | Avg win / loss R | Max DD | 2019-22 | 2023-26 | Stress | ±20% N=2/N=4/k=0.8/k=1.2 | vs random direction (CI) | Lockbox n / Rs |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| H018f (1m) | BOS continuation | **PARK-INCONCLUSIVE (leaning KILL; pricer gate unmet)** (low) | 10533 | -158 (-170..-146) | -2.408% | -12 (-24..+0) | 64% | 29% | +637 / -480 | +nan / +nan | +1,663,227 | -146 | -167 | n/a | -1,009/-999/-1,010/-1,007 | n/a (n/a..n/a) | 793 / -113 |
| H018g (5m) | BOS continuation | **PARK-INCONCLUSIVE (leaning KILL; pricer gate unmet)** (low) | 2091 | -100 (-161..-40) | -1.097% | +46 (-15..+106) | 28% | 31% | +1,565 / -844 | +nan / +nan | +248,289 | -96 | -103 | n/a | -1,051/-1,031/-967/-979 | n/a (n/a..n/a) | 122 / -346 |
| H018h (15m) | BOS continuation | **PARK-INCONCLUSIVE (leaning KILL; pricer gate unmet)** (low) | 634 | -142 (-281..+3) | -1.559% | +5 (-134..+150) | 22% | 29% | +2,182 / -1,092 | +nan / +nan | +106,104 | -28 | -231 | n/a | -1,016/-1,050/-980/-1,079 | n/a (n/a..n/a) | 41 / -383 |
| H018f (1m) | CHOCH follow-through | **PARK-INCONCLUSIVE (leaning KILL; pricer gate unmet)** (low) | 22696 | -187 (-200..-173) | -2.824% | -41 (-54..-27) | 43% | 27% | +1,112 / -659 | +nan / +nan | +4,238,723 | -196 | -179 | n/a | -1,067/-1,086/-1,073/-1,075 | n/a (n/a..n/a) | 1637 / -118 |
| H018g (5m) | CHOCH follow-through | **PARK-INCONCLUSIVE (leaning KILL; pricer gate unmet)** (low) | 4087 | -60 (-120..+2) | -0.179% | +85 (+24..+147) | 20% | 28% | +2,453 / -1,042 | +nan / +nan | +254,492 | -58 | -62 | n/a | -981/-787/-860/-870 | n/a (n/a..n/a) | 291 / +6 |
| H018h (15m) | CHOCH follow-through | **PARK-INCONCLUSIVE** (low) | 1254 | -10 (-130..+110) | +1.192% | +134 (+14..+254) | 17% | 31% | +2,506 / -1,145 | +nan / +nan | +102,363 | -24 | +0 | n/a | -721/-657/-593/-563 | n/a (n/a..n/a) | 119 / +573 |

## Head-to-head (development mean net Rs/trade difference, bootstrap 95% CI)

| Instrument | Form | Comparison | Difference | 95% CI | Meaningful? |
|---|---|---|---|---|---|
| Cash MIS stocks (actual prices) | BOS continuation | 5m - 15m | -1 | -2..+1 | no |
| Cash MIS stocks (actual prices) | CHOCH follow-through | 5m - 15m | -2 | -4..-0 | yes |
| Index futures-equivalent (actual index prices) | BOS continuation | 1m - 5m | -39 | -178..+97 | no |
| Index futures-equivalent (actual index prices) | BOS continuation | 5m - 15m | +14 | -377..+407 | no |
| Index futures-equivalent (actual index prices) | BOS continuation | 1m - 15m | -25 | -403..+340 | no |
| Index futures-equivalent (actual index prices) | CHOCH follow-through | 1m - 5m | -210 | -353..-69 | yes |
| Index futures-equivalent (actual index prices) | CHOCH follow-through | 5m - 15m | -280 | -637..+70 | no |
| Index futures-equivalent (actual index prices) | CHOCH follow-through | 1m - 15m | -490 | -806..-165 | yes |
| Index 1-ITM options (SEMI-SYNTHETIC) | BOS continuation | 1m - 5m | -58 | -120..+3 | no |
| Index 1-ITM options (SEMI-SYNTHETIC) | BOS continuation | 5m - 15m | +42 | -117..+203 | no |
| Index 1-ITM options (SEMI-SYNTHETIC) | BOS continuation | 1m - 15m | -16 | -165..+131 | no |
| Index 1-ITM options (SEMI-SYNTHETIC) | CHOCH follow-through | 1m - 5m | -126 | -189..-64 | yes |
| Index 1-ITM options (SEMI-SYNTHETIC) | CHOCH follow-through | 5m - 15m | -51 | -186..+84 | no |
| Index 1-ITM options (SEMI-SYNTHETIC) | CHOCH follow-through | 1m - 15m | -177 | -300..-56 | yes |

## Notes

- stocks loaded: 218; stocks have no 1m history -> H018f is index-only
- Sensitivity for options rows = futures-equivalent sensitivity on the same signals (pricer not rerun).
- 15m here is executed on the finer path (1m index / 5m stocks); H018a/b executed 15m on 15m bars.
