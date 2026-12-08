# Gemini replay of 2026-12-08 (paper, does NOT count in the competition)

Model gemini-3.6-flash, same instructions as the live Trader C (`results/comp/gemini/brief.md`), run after the close on 2026-12-08. At each checkpoint it saw only the market data, its own book, its journal and the news headlines that existed at that time. Decisions were time-stamped one minute after the checkpoint and filled by the competition engine on later real quote snapshots (ask to buy, bid to sell, depth, charges).

Checkpoints answered: 12 of 22 with market data (2 slots before the feed started had no data).

## Result

- Trades closed: 1, realised net ₹+2,894, charges ₹60
- Capital at close: ₹33,894

## Trades

| id | contract | opened | closed | entry | exit | reason | net ₹ |
|---|---|---|---|---:|---:|---|---:|
| G-20261208-01 | NFO:NIFTY26D0826000CE | 10:05 | 10:16 | 46.65 | 92.1 | index target 26,040 | +2,894 |

## Unfilled / rejected / other events

- none

## Every decision (in order)

- 10:05 **open** G-20261208-01 NFO:NIFTY26D0826000CE qty 65 limit 48.0 stop 32.0: NIFTY opened strong at 25,885 and has steadily rallied to 25,989 high. Aggressive put writing at 25,900/25,950/26,000 strikes signals institutional support driving toward a 26,000 expiry breakout.
- 10:20 **skip** : NIFTY expanded vertically from 26,000 to 26,057 between 10:14 and 10:18 IST on expiry day. Chasing the top of a 50-point parabolic leg presents poor risk-reward; awaiting price consolidation or a retest of the 26,010-26,025 breakout zone.
- 10:35 **skip** : NIFTY extended vertically from 25,980 to 26,129 (+150 pts) and is currently in a pullback toward 26,080-26,100 support. Standing aside to observe if a solid higher-low forms near 26,080 before looking for re-entry.
- 10:50 **skip** : NIFTY is consolidating between 26,050 support (put writing) and 26,100 resistance (heavy call writing) after pulling back from 26,130 high. Premium decay on 0DTE options is rapid during chop. Preserving morning gains (+₹2,894) and standing aside.
- 11:05 **skip** : NIFTY trapped in tight consolidation near 26,086 after morning peak of 26,129. Massive open interest accumulation at 26,100 CE (+9.5M) and 26,100 PE (+17.9M) indicates strong straddle pinning on expiry day. High risk of premium decay; standing aside to protect ₹+2,894 profit until 26,130 breakout or 26,050 breakdown.
- 11:20 **skip** : NIFTY consolidating in a narrow range around 26,100 ATM with heavy 26,100 CE and PE straddle writing on expiry day. Standing aside to protect ₹+2,894 daily profit until clear breakout above 26,130 or breakdown below 26,050.
- 11:35 **skip** : NIFTY extended to a new intraday high of 26,142 post-breakout above 26,129, but is encountering heavy call OI concentration at 26,150 and 26,200 strikes on expiry day. Standing aside to protect ₹+2,894 realized gains and await a structural retest of 26,115 or a decisive breakout above 26,150.
- 11:50 **skip** : NIFTY consolidating in a tight 26,100-26,118 range following a pullback from 26,142 high. Expiry theta decay is high; awaiting a clean breakout above 26,145 or structural breakdown before committing.
- 12:05 **note** : 12:04 replay checkpoint missed: API failed
- 12:20 **skip** : NIFTY trapped in 26,000-26,100 straddle pin on expiry day with heavy 26,100 CE and 26,000 PE writing. High theta decay risk; preserving ₹+2,894 realized gains.
- 12:35 **note** : 12:34 replay checkpoint missed: API failed
- 12:50 **skip** : NIFTY trapped in a tight intraday range between 26,020 and 26,050 at 12:49 IST on expiry day. Massive 26,100 CE OI (+24.8M) caps upside while heavy 26,000 PE OI (+22.3M) underpins support. Accelerating theta decay in 0-DTE options makes long setups unfavourable during mid-day consolidation; standing aside to protect ₹+2,894 realized profit.
- 13:05 **skip** : NIFTY swept liquidity below 26,000 down to 25,987 before quickly recovering back to ~26,010-26,018. While 26,000 PE writing remains strong (+19.9M OI), index remains trapped between 26,000 floor and 26,050/26,100 CE resistance. Standing aside past 13:00 IST on 0-DTE expiry to protect ₹+2,894 realized gains.
- 13:20 **skip** : NIFTY experiencing sharp 0-DTE whipsaws (spiked to 26,076 at 13:13 before dropping to 26,009 at 13:18). Strong OI buildup at 26,000 PE (+1.99 Cr) and 26,100 CE (+2.33 Cr) indicates range pinning with severe theta decay risk. Standing aside to preserve ₹+2,894 realized gains.
- 13:35 **note** : 13:34 replay checkpoint missed: API failed
- 13:50 **note** : 13:49 replay checkpoint missed: API failed
- 14:05 **note** : 14:04 replay checkpoint missed: API failed
- 14:20 **note** : 14:19 replay checkpoint missed: API failed
- 14:35 **note** : 14:34 replay checkpoint missed: API failed
- 14:50 **note** : 14:49 replay checkpoint missed: API failed
- 15:05 **note** : 15:04 replay checkpoint missed: API failed
- 15:20 **note** : 15:19 replay checkpoint missed: API failed

## Limits of this replay

- One run of the model. With the same inputs another run could choose differently.
- News: the RSS feeds were read after the close and filtered by publication time, so headlines that had already dropped off a feed are missing, and a feed's timestamps are taken as given.
- The market data at each checkpoint is the newest snapshot at or before it; live, the summary files are refreshed every 3 minutes, so live data can be up to ~3 minutes older.
- Claude and ATLAS traded this day live; this replay was produced afterwards, so it is a check of how Gemini behaves, not a fair head-to-head result.
