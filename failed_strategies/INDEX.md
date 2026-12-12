# Strategies that did NOT work - code bundle

Built 12 Dec 2026 from the repo. Each folder holds the code exactly as tested. Verdicts and numbers are from the
result files / research_log.md / hypothesis_log.csv (all after full Indian costs). NOTHING here is live.

NOT included (they work or are still undecided): gapgo_v1 (live), H014 afternoon trend (live, PARK leaning KEEP),
NIFTY 60m demand zone (live), S3 momentum, H013/H015/H016/H017/H019 (PARK), H018c (PARK).

| # | Strategy | Verdict | Key number | Code | Result file |
|---|---|---|---|---|---|
| 1 | Afternoon trend on index futures, OOS walk-forward (H001) | KILL | -Rs 86/trade OOS, CI -915..+784, n 268 | `algo/trendval.py`, `algo/trendval_sens.py` | results/trend_validation.md |
| 2 | Afternoon trend as index FUTURES for this fund | REJECT (not tradeable at Rs 31k) | 2023-26 +Rs 2,851/trade but margin ~Rs 2 lakh/lot; planned loss Rs 4k+/lot | `algo/trendfut.py` | results/trendfut.md |
| 3 | Long straddle/strangle, iron butterfly, options microstructure (H002/H003) | KILL | 31 of 32 long-vol variants negative; ironfly fails | `algo/optlab/core.py`, `algo/optlab/eod.py`, `algo/optlab/intraday.py`, `algo/optlab/ironfly.py`, `algo/optlab/capital.py`, `algo/optlab/settle_check.py` | results/opt_verdict.md |
| 4 | Opportunity engine: directional cells from market conditions (H004) | KILL | all cells lose after costs (index -10..-17 pts, stocks -0.05..-0.18%) | `algo/opp/engine.py`, `algo/opp/index.py`, `algo/opp/stocks.py`, `algo/opp/analysis.py` | results/opp_report.md |
| 5 | Option OI walls as support/resistance (H005) | KILL | wall vs other strikes t +0.9: no edge | `algo/oiwall.py` | results/oiwall.md |
| 6 | EQL/EQH liquidity sweep, owner's SMC spec (H006) | KILL | no variant passed train + validation | `algo/eql.py`, `algo/eql_report.py`, `algo/eql_live.py` | results/eql_engine.md |
| 7 | Sweep -> confirmation candle -> ATM CE/PE | REJECT | unseen 2023-26 -Rs 817/trade, t -2.2 | `algo/sweep_rd.py` | results/sweep_rd.md |
| 8 | Daily EMA 9/21 filter on live stock signals (H008) | KILL / NOT ADOPTED | no lift | `algo/emafilter.py` | results/emafilter.md |
| 9 | EMA 9/21 crossover, 2% and 5% stop, F&O stocks daily | REJECT | fails pre-registered rule | `algo/emax.py` | results/ema.md |
| 10 | MACD(12,26,9) crossover, 5% stop, F&O stocks daily | REJECT | fails pre-registered rule | `algo/macdx.py` | results/macd.md |
| 11 | RSI(14) cross-up 25, 10% stop, F&O stocks daily | REJECT | fails pre-registered rule | `algo/rsi25.py` | results/rsi25.md |
| 12 | NIFTY range breakout + resistance-twice breakout (owner's) | REJECT | A: random longs beat it; B: +0.03%/trade, 1 of 3 eras | `algo/rangebo.py` | results/rangebo.md |
| 13 | Quick CE/PE scalps (breakout, retest, day-high reversal, round levels) | REJECT | quick exits lose like random; day-high break -Rs 1.0 lakh as options | `algo/scalps.py` | results/scalps_test.md |
| 14 | Day high/low reversal fade (768 variants per side) | REJECT | no variant survives | `algo/reversal.py` | results/reversal_test.md |
| 15 | Five intraday index setups (PDH/PDL sweep, opening drive, squeeze, NR7, ORB) as index options | REJECT (gap & go stocks variant in the same file is the LIVE gapgo_v1) | ORB-60 as options NIFTY -Rs 100/trade, BANKNIFTY -Rs 98 | `algo/setups.py` | results/setups_test.md |
| 16 | Directional index strategy search (walk-forward) | REJECT | off if no edge; nothing survived | `algo/directional.py` | results/directional_test.md |
| 17 | Bearish supply-zone reversal (PUTs) | REJECT | t < 1 everywhere; walk-forward never on | `algo/supply.py` | results/supply_test.md |
| 18 | Demand zone on F&O stocks (and BANKNIFTY) | REJECT | stocks: random entry earns the same (survivorship drift); BANKNIFTY t 1.4 | `algo/stockdemand.py` | results/stock_demand.md |
| 19 | Data-driven CE/PE rule discovery (ridge model) | NOT GOOD ENOUGH | 2023-26 +Rs 248/trade, t 0.7 | `algo/discover.py` | results/discover.md |
| 20 | Cross-sectional F&O stock ranking | NO TRADEABLE EDGE | best rule 2023-26 +0.061%/trade, t 1.1 | `algo/xsec.py` | results/xsec.md |
| 21 | NIFTY price-action event engine + breadth study (21 claims) | REJECT / FAIL | 0 of 21 breadth claims pass; no price-action event pays | `algo/nifty/events.py`, `algo/nifty/sim.py`, `algo/nifty/study.py`, `algo/nifty/context.py`, `algo/nifty/report.py`, `algo/nifty/retest.py`, `algo/nifty/breadth.py`, `algo/nifty/breadth_x.py`, `algo/nifty/combo.py`, `algo/nifty/dims.py`, `algo/nifty/why.py`, `algo/nifty/hod.py` | results/nifty_engine.md |
| 22 | Shared trade-management machine: partials/BE/trail/time stop (H012) | KILL | worse than plain exits | `algo/atlas/research/mgmt_ab.py` | results/atlas_v2/H012_mgmt_ab.md |
| 23 | Raw SMC BOS/CHOCH on index futures (H018-v0) | KILL | BOS -Rs 686, CHOCH -Rs 736 per trade | `algo/atlas/research/smc.py` | results/atlas_v2/H018_smc_structure.md |
| 24 | SMC BOS/CHOCH + pullback, 15m and MTF 15m/5m/1m, 1m/5m/15m (H018a/b/d/e/f/g/h) | KILL (stocks, index futures) | stocks ~-Rs 27..-31/trade (n 43k-166k); index futures -Rs 586..-1,076 | `algo/atlas/features/smc_structure.py`, `algo/atlas/research/h018.py`, `algo/atlas/research/h018de.py`, `algo/atlas/research/h018fgh.py` | results/atlas_v2/H018fgh.md |
| 25 | External: Raahi naked OTM grid / WAVE futures grid | REJECT | WAVE -Rs 20.2 lakh, PF 0.90 | `algo/ext_raahi.py` | results/ext_raahi.md |
| 26 | External: daily gap-down buy (intraday-research) | REJECT | +6 bps OOS; can't pay option decay | `algo/ext_gapfade.py` | results/ext_gapfade.md |
| 27 | External: options-day-trader-agent playbook | REJECT | 2015-26 -Rs 4.38 lakh, PF 0.73 | `algo/ext_odta.py` | results/ext_odta.md |
| 28 | External: AI-trader rule layer | REJECT | -Rs 22.2 lakh, PF 0.60, 0/12 years | `algo/ext_aitrader.py` | results/ext_aitrader.md |
| 29 | External: quant-trading collection (MACD, AO, SAR, HA, RSI, Dual Thrust...) | REJECT | none beats buy-and-hold after costs | `algo/ext_quant.py` | results/ext_quant.md |
| 30 | External: 09:20 short strangle | REJECT | real prices, 10% below open: -Rs 81k..-2.3 lakh | `algo/ext_strangle.py` | results/ext_strangle.md |
| 31 | External: 09:20 short straddle | REJECT | 5% below open: NIFTY -1.5 lakh, BANKNIFTY -3.1 lakh | `algo/ext_straddle.py` | results/ext_straddle.md |
| 32 | External: VIX x DTE adaptive strangle | REJECT | blind 2023-26 -Rs 40.7k, Sharpe -0.59 | `algo/ext_vixstrangle.py` | results/ext_vixstrangle.md |
| 33 | External: Stoch RSI + Supertrend | REJECT | -Rs 920..-1,125 per futures trade, 0/12 years | `algo/ext_stochst.py` | results/ext_stochst.md |
| 34 | External: india-trading-bot ORB / EMA+ADX / RSI2 | REJECT | ORB net -Rs 270..-560/trade, 0/12 years | `algo/ext_itb.py` | results/ext_itb.md |
| 35 | External: max pain / PCR | REJECT | max pain loses to previous close as a guess | `algo/ext_maxpain.py` | results/ext_maxpain.md |
| 36 | External: EMA + std-dev optimizer (BankNifty) | REJECT | 0/96 combos profitable; -Rs 28 lakh blind | `algo/ext_emastd.py` | results/ext_emastd.md |
| 37 | Price-action / MTF engine (A0/A1/B/C) on index + stocks | REJECT (code deleted 5 Dec, restored from git) | index net -0.10..-0.16R; stocks -0.15..-0.21R; 0 of 168 variants pass | `algo/mtf/__init__.py`, `algo/mtf/candles.py`, `algo/mtf/pa.py`, `algo/mtf/quality.py`, `algo/mtf/risk.py`, `algo/mtf/signals.py`, `algo/mtf/structure.py` | (results deleted with the code; see research_log 4 Dec) |
| 38 | Chart & candle patterns with confirmation, 1:2 exits | REJECT (code deleted 5 Dec, restored from git) | -0.039R vs random -0.042R; best combos -Rs 362/trade as options | `algo/patterns.py` | (see research_log 4 Dec) |
| 39 | Popular setups: OHL, CPR, Camarilla, NR4/NR7, weekday | REJECT (code deleted 5 Dec, restored from git) | no better than random 2023-26; stocks all lose after costs | `algo/popular.py` | (see research_log 4 Dec) |

Also included: results/research_log.md and results/atlas_v2/hypothesis_log.csv (full history).
