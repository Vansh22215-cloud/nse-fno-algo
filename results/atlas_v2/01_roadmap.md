# ATLAS v2 - roadmap to 1 Jan 2027 (owner's goal: the strongest options capability for NIFTY, SENSEX and stock options)


**Owner's standing rule (11 Dec): few setups, only ones that work very well.** It applies to everything:
- ATLAS ends up with a small number of setups. Each must have a KEEP verdict, and all attention goes to those.
- A setup that is only "a bit positive" is dropped, not kept "just in case".
- Research may test many ideas. Only KEEPs reach ATLAS, and a new setup must beat or clearly complement the ones already live.
- Existing live rules get KEEP/KILL too (H013 stock options, H014 index trend). A KILL means recommending removal.
- Nothing is perfect: the bar is a proven net edge after costs on enough trades, not perfection.

**The hard fact that shapes the plan.** Intraday option backtests need real intraday option prices, and those don't exist for the past.
- Kite keeps none for expired contracts. NSE/BSE publish only end-of-day prices.
- Our own captures start on 30 Nov 2026.
- So by 1 Jan, any **intraday** option rule will be at most about 20 sessions old. Its verdict will be PARK-INCONCLUSIVE whatever it shows.

What *can* be proven by 1 Jan:
- **Long samples:** the trade-management engine, tested on stock and index price paths (2015 onward).
- **Multi-day option strategies:** tested on real end-of-day option prices (bhavcopy, 2019 onward).
- **Stock options vs cash:** head-to-head on end-of-day prices.

| Week | Build | Acceptance |
|---|---|---|
| **11-13 Dec (done/now)** | Phase 1a: contract registry archiver, daily 1-min option + OI capture (NIFTY, SENSEX, 20 stocks), lake + resumable fetch + gap report, gapgo_v1 lock, CI on every push | Tests pass; first archive and capture committed. Running from today. |
| **14-18 Dec** | Phase 1b: full EOD option history for every index + stock option, NSE and BSE (SENSEX); a `source`-tagged option chain reconstructor; cost model in one config with a contract-note reconciliation test; liquidity scoreboard from captures | A chain for any expiry since 2019 is reconstructable; costs match a real contract note within Rs 1 (the owner sends one contract note) |
| **19-24 Dec** | Phase 2-3: event-driven engine on a DataView that cannot see the future (shuffle test); features (structure, levels, VWAP bands, ORB, volatility/VIX regime) each with a no-future test; YAML strategy spec | The engine reproduces gapgo_v1 exactly; a new hypothesis is testable from YAML alone |
| **26-31 Dec** | Phase 4-6: trade-management state machine vs fixed 1R/2R vs pure trail (stocks + index, 2015 onward); S3 KEEP/KILL; multi-day index and stock option strategies on EOD bhavcopy vs their cash/futures equivalent; first look at captured intraday options (labelled INCONCLUSIVE) | Published comparison tables in the reporting standard; every result in hypothesis_log.csv |
| **1 Jan** | Verdict report: what ATLAS should trade in options and how it should manage exits, with sample sizes | No strategy is promoted on fewer than 30 trades |

Not touched along the way: the live alerts, gapgo_v1, the competition rules. Any live change goes to the owner as a proposal with its evidence.
