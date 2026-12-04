# ATLAS Multi-Timeframe Intelligence Engine — Phase 1: Repository audit and integration plan

Date: 4 Dec 2026. Repo: `nse-fno-algo` (branch `main`). Audit written before any engine code.

## 0. Spec vs this repository — corrections first

The specification names several components that **do not exist in this repository**:

| Spec says | Reality here |
|---|---|
| "Preserve the existing 55 passing tests" | **26 tests** exist and pass (`tests/`, 9 files). The baseline is 26. |
| "VANTAGE indicators" | No such module. Indicators are computed inline where needed (EMA, ATR, RSI in `ext_*`, `setups.py`, `stockscan.py`). |
| "Strategy Foundry / Auto-Lab" | No such module. The research harness is a set of scripts (`research.py`, `robust.py`, one file per test) + `results/research_log.md`. |
| "survivor and wave" strategies | They come from github.com/Raahi-Bhushan/trading-algo. Here they exist **only as a rejected backtest** (`algo/ext_raahi.py`, `results/ext_raahi.md`). They were never live and stay inactive. |
| "Kite WebSocket for live updates" | The live system runs as **scheduled GitHub Actions jobs** (no always-on server). It polls Kite REST at checkpoints. See §6. |

## 1. Architecture (what exists)

```
config/fund.json            owner's real balance (alerts sized to it)
GOAL.md                     targets + hard risk rules (5%/trade, 10%/day, fit the fund, no real orders)
data/                       Kite candles (parquet): NIFTY, BANKNIFTY, INDIAVIX x minute/5/15/60/day 2015 - 27 Nov 2026
  bhav/, bhav_oi/           NSE F&O bhavcopy (real daily option OHLC/OI, 2019+)
  options/                  REAL intraday option candles captured live (index + signalled stocks) since late Nov 2026
  stocks/ (Actions cache)   F&O stocks 5-minute + day, 2015+  (too large for git)
algo/
  kite.py        read-only Kite client (login, historical candles; 3 req/s limit)        <- DATA SOURCE
  download.py    index history downloader;  stocks.py: stock downloader + 5 setups
  research.py    data loader `load()`, Black-Scholes + VIX smile option model, walk-forward harness
  options.py     lots, strikes, expiries, Zerodha charges;  smile.py / calibrate.py / bhav.py: real-price checks
  robust.py      probabilistic + deflated Sharpe (multiple-testing control)
  live.py        LIVE paper trader: index strategies (trend, demand), risk caps, fund, alerts      <- LIVE
  fnostocks.py   LIVE stock book (gap & go + S3 institutional): scan, alerts (MIS from 7 Dec), paper   <- LIVE
  stockscan.py   S3 institutional scanner;  mis_book.py: MIS sizing / replay
  tg.py          Telegram (login link, alerts, dashboard);  dashboard.py: end-of-day P&L
  tips.py        outside tips checker
  ext_*.py, popular.py, patterns.py, scalps.py, setups.py, reversal.py, demand*.py, supply.py, directional.py,
  exits.py, portfolio.py, realtest.py, lagtest.py, review_week.py   -> research scripts (each -> results/*.md)
.github/workflows/  login.yml, live.yml (index checkpoints), stocks.yml (stock data + live + research steps),
                    telegram.yml, download.yml.  Triggered by scheduled tasks (GitHub cron is unreliable).
```

## 2. Dependency map (live path)

```
scheduled task -> workflow_dispatch -> live.yml   -> live.py  -> kite.py (REST candles/quotes)
                                                              -> options.py (charges, contracts), tg.py (alerts)
                                    -> stocks.yml -> fnostocks.live -> kite.py, stockscan.py, mis_book.py, live.py (fund, caps), tg.py
15:36 task          -> closecap / fnostocks.paper / dashboard.py -> results/*.json -> git push
```
Research scripts depend on `research.load`, `options`, `robust`; nothing live imports them (safe to add).

## 3. Data coverage (validated today — Phase 2 preview)

| Series | Rows | Days | Full days (375 min) | Partial | Dups | Bad OHLC | Volume |
|---|---|---|---|---|---|---|---|
| NIFTY 1-min | 1,098,798 | 2,943 | 2,897 | 43 (Muhurat specials, 24 Feb 2021 NSE outage) | 0 | 0 | **always 0** |
| BANKNIFTY 1-min | 1,098,751 | 2,943 | 2,896 | 44 | 0 | 0 | always 0 |
| INDIAVIX 1-min | 1,098,411 | 2,942 | 2,897 | 42 | 0 | 2,547 (VIX ticks) | always 0 |

- 7 trading days exist in the daily file but not in the minute file (to be listed in the coverage report).
- 584 index minutes fall outside 09:15-15:29 (special sessions) — must be excluded by the session calendar.
- **Index volume is zero** (indices have no traded volume): volume confirmation on NIFTY/BANKNIFTY needs the
  **near-month futures** volume, which is NOT stored yet. Kite serves expired futures only as `continuous` data.
- 3-minute and 30-minute candles are not stored; they can be built exactly from 1-minute (no look-ahead).
- SENSEX: not stored (BSE index; Kite token 265). Can be downloaded; moves ~1:1 with NIFTY.
- F&O stocks: 5-minute + day only (Actions cache). 1-minute stock history would be ~200 stocks x 1.1M rows
  (several GB, ~1.5 h of downloads at 3 req/s) — possible but heavy; needed only for 1/3-min stock entries.
- Options: real history = bhavcopy (daily OHLC, 2019+) + live captures (intraday, since late Nov 2026). The spec
  forbids fabricated option prices: **option-level results must use these real prices** (daily-bar checks for
  2019+, intraday only for the captured weeks). Model prices can be shown only as clearly labelled estimates.
- Survivorship: the stock universe is today's F&O list; delisted / removed stocks are missing (bias toward
  survivors). The spec's NSE-bhavcopy route for removed stocks is the fix (marked as a separate source).

## 4. Integration plan

New, isolated package `algo/mtf/` — nothing existing is rewritten; live strategies untouched.

| Module (spec name) | File | Reuses |
|---|---|---|
| candle_engine, timeframe_engine, data_quality | `algo/mtf/candles.py`, `algo/mtf/quality.py` | `data/*_minute.parquet`, `kite.py` |
| universe_manager, kite_market_data | `algo/mtf/universe.py` | `fnostocks.universe`, `_nfo`, `kite.py` |
| market_structure, support_resistance, supply_demand, liquidity | `algo/mtf/structure.py`, `levels.py`, `liquidity.py` | swing logic from `patterns.py` |
| candlestick_patterns, chart_patterns, reversal, breakout | `algo/mtf/patterns.py` | `algo/patterns.py` detectors (already tested) |
| volume_momentum, volatility | `algo/mtf/indicators.py` | — |
| confluence_engine, setup_discovery | `algo/mtf/confluence.py`, `discovery.py` | — |
| backtest_engine, walk_forward | `algo/mtf/backtest.py` | `robust.py` (deflated Sharpe), `options.charges`, `mis_book.mis_charges` |
| risk_engine | `algo/mtf/risk.py` | `live.cap_price`, `mis_book.mis_size` |
| signal_engine, telegram_integration | `algo/mtf/signals.py` | `tg.py` / `live.tell` (signal-only, dedup, cooldown) |
| tests | `tests/test_mtf_*.py` | — |

Every new feature is switched by `config/mtf.json` (default: research only, live signals OFF until Phase 8).

## 5. Files to create / modify

- Create: `algo/mtf/*.py`, `tests/test_mtf_*.py`, `config/mtf.json`, `docs/mtf/*.md`, `results/mtf_*.md`.
- Modify (small, later phases only): `.github/workflows/stocks.yml` / `live.yml` (add steps), `algo/download.py`
  (3/30-min not needed; add futures-continuous + SENSEX download). No change to `live.py` / `fnostocks.py` logic.

## 6. Risks and constraints

1. **No always-on process**: GitHub Actions jobs run minutes, not all day. A Kite WebSocket tick processor
   needs a server running 09:15-15:30 (a small VPS, ~Rs 500-1,000/month) — the owner's decision. Until then the
   engine runs at scheduled checkpoints on COMPLETED candles from Kite REST (which also guarantees no
   incomplete-candle use). 1-minute entry timing is therefore not achievable live today.
2. **Multiple testing**: the spec's discovery space is huge; ~1,600 combinations in `patterns.py` already gave
   ~10 expected false positives by luck. Selection must be done on 2015-22 only, judged on 2023-26 once, with deflated
   Sharpe. Expect most or all candidates to fail — the engine must be allowed to say NO TRADE.
3. **Prior evidence**: 9 chart/candle patterns x 3 timeframes x 4 filters (patterns.md), 12 popular setups,
   scalps, ORB, CPR, Camarilla, NR7 and 23 external repos were all rejected on NIFTY/BANKNIFTY options. The new
   engine adds structure/liquidity/confluence and stock coverage; it should not re-run the same tests and call
   them new.
4. Kite rate limits (3 req/s historical) and token expiry each morning (existing login flow handles it).
5. Live breakage: avoided by isolation (new package, own config switch, own tests; existing 26 tests kept).

## 7. External repos (owner: "check all those GitHub repos too")

All 23 repos tested so far were rejected as trading systems (`results/research_log.md`, 4 Dec): Raahi-Bhushan (survivor,
wave), abhishinde24, bhavesh0009, dhruvYadavjii, je-suis-tm, Kd6669, sahilempire, JATINDHURVE, palaemon-codes,
mdsohelmondal, pandiyan07, amitkumarpatel, CHRIS5992, kfinance, deshwalmahesh, atrybyme, buzzsubash, chandrunit,
veho617, vishalagar, NeuroTechh, iamsanaur, krishyaa06 (its deflated-Sharpe check was ADOPTED as a tool). New links will be tested the same way.

## 8. Phases

1 audit (this file) · 2 data coverage + validation · 3 candle/timeframe engine + no-look-ahead tests ·
4 technical modules · 5 confluence + discovery · 6 backtest + walk-forward · 7 selection report ·
8 live signal-only Telegram · 9 paper / forward validation. Each phase is tested before the next starts.
