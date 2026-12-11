# H018 - Rule-based SMC market structure (results)

Pre-registration: H018_smc_structure_prereg.md (frozen before these results). Development = 2019 to Jun 2026;
lockbox = Jul 2026 onward (shown last, read after the verdict). Rs per trade after full costs.
Index option prices are SEMI-SYNTHETIC -> option verdicts are capped at PARK. Research only - no live signal.

## H018a / H018b - standalone

| Test | Verdict | n (dev) | Rs/trade (95% CI) | 2019-22 | 2023-26 | Stress | ±20% (N=2/N=4/k=0.8/k=1.2) | Random-dir control | Setup - control (CI) | Cost drag | Max DD | Lockbox n / Rs |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| H018a cash MIS stocks | **KILL** | 51438 | -30 (-32..-29) | -28 | -33 | -53 | -31/-31/-30/-31 | -31 | +1 (-1..+3) | 50% | +1,547,024 | 3250 / -31 |
| H018b cash MIS stocks | **KILL** | 43698 | -27 (-29..-25) | -24 | -29 | -50 | -26/-28/-27/-28 | -32 | +5 (+4..+7) | 50% | +1,161,749 | 3534 / -25 |
| H018a index futures-equivalent | **KILL** | 657 | -985 (-1,351..-618) | -229 | -1,590 | -1,613 | -1,022/-1,050/-980/-1,079 | -866 | -119 (-511..+271) | 54% | +676,034 | 43 / -1,728 |
| H018a index 1-ITM options (semi-synthetic) | **PARK-INCONCLUSIVE (leaning KILL; pricer gate unmet)** | 634 | -142 (-281..+3) | -28 | -231 | n/a | -1,022/-1,050/-980/-1,079 | n/a | n/a (n/a..n/a) | 22% | +106,104 | 41 / -383 |
| H018b index futures-equivalent | **KILL** | 1280 | -586 (-923..-257) | -274 | -810 | -1,217 | -721/-656/-593/-563 | -888 | +302 (-44..+647) | 42% | +810,429 | 120 / -739 |
| H018b index 1-ITM options (semi-synthetic) | **PARK-INCONCLUSIVE** | 1254 | -10 (-130..+110) | -24 | +0 | n/a | -721/-656/-593/-563 | n/a | n/a (n/a..n/a) | 17% | +102,363 | 119 / +573 |

Baselines (same period, same cost model): gapgo_v1 dev +17/trade n=3653 (H012 published eod +16); H014 (re-simulated here) dev +1,192/trade n=133 (published +1,254 n=142)

## H018c - structure overlays

| Base | Test | Verdict | n dev | Kept | Rs/trade all -> kept (dropped) | Kept - dropped (CI) | Halves (n kept, diff) | ±20% diff | Total Rs all -> kept | Max DD all -> kept | Lockbox kept n / Rs |
|---|---|---|---|---|---|---|---|---|---|---|---|
| gapgo_v1 cash MIS | 15m AND 60m aligned (primary) | **PARK-INCONCLUSIVE** | 3653 | 2973 | +17 -> +19 (+12) | +7 (-30..+40) | 1520 / +37; 1453 / -29 | +19/+1/+8/+7 | +63,744 -> +55,598 | +13,567 -> +10,558 | 198 / -2 |
| gapgo_v1 cash MIS | 15m aligned (O1) | **reported only** | 3653 | 3420 | +17 -> +15 (+48) | -33 (-106..+30) | 1753 / -41; 1667 / -18 | +10/-18/-33/-19 | +63,744 -> +52,568 | +13,567 -> +11,849 | 229 / -8 |
| gapgo_v1 cash MIS | 60m aligned (O2) | **reported only** | 3653 | 3047 | +17 -> +19 (+8) | +11 (-28..+47) | 1570 / +36; 1477 / -17 | +22/+4/+11/+12 | +63,744 -> +58,703 | +13,567 -> +10,209 | 201 / -3 |
| H014 index options | 15m AND 60m aligned (primary) | **PARK-INCONCLUSIVE** | 133 | 87 | +1,192 -> +903 (+1,740) | -837 (-2,109..+440) | 56 / -1,095; 31 / -312 | -578/-914/-837/-797 | +158,556 -> +78,521 | +22,744 -> +19,186 | 6 / +2,914 |
| H014 index options | 15m aligned (O1) | **reported only** | 133 | 122 | +1,192 -> +1,334 (-383) | +1,717 (+444..+2,793) | 82 / +1,574; 40 / +2,712 | +1,833/+762/+1,717/+1,717 | +158,556 -> +162,772 | +22,744 -> +18,954 | 9 / +2,263 |
| H014 index options | 60m aligned (O2) | **reported only** | 133 | 92 | +1,192 -> +890 (+1,870) | -980 (-2,364..+314) | 61 / -1,272; 31 / -312 | -943/-1,108/-980/-937 | +158,556 -> +81,887 | +22,744 -> +19,834 | 6 / +2,914 |

| Base | Trailing exit X | Verdict | n dev | Rs/trade base -> X | X - base (CI) | Halves | ±20% diff | Max DD base -> X | X exits | Lockbox n / diff |
|---|---|---|---|---|---|---|---|---|---|---|
| gapgo_v1 cash MIS | 15m invalidation break | **PARK-INCONCLUSIVE** | 3653 | +17 -> +16 | -1 (-3..+0) | -3/+1 | -0/+0/-1/-1 | +13,567 -> +13,154 | {'15:15': 1998, 'stop': 1288, 'structure': 367} | 244 / +1 |
| H014 index options | 15m invalidation break | **PARK-INCONCLUSIVE** | 133 | +1,192 -> +1,192 | +0 (+0..+0) | +0/+0 | +0/+0/+0/+0 | +22,744 -> +22,744 | {'loss_cap': 67, '15:15': 63, 'index_stop': 3} | 9 / +0 |

## Notes

- stocks loaded: 218
