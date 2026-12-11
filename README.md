# NSE F&O algo

Signals and paper trading only - it never places orders. Kite Connect is used read-only.

## The two systems (owner, 11 Dec 2026)
There are exactly two trading systems in this repository, both paper only:

| | **ATLAS** | **Claude** |
|---|---|---|
| What it is | The live, programmed system (`algo/live.py`, `algo/fnostocks.py`, `algo/mis_book.py`): stock gap & go + S3 (intraday MIS), NIFTY afternoon trend, NIFTY demand-zone call. Sends the Telegram signals. | Claude's own discretionary paper trader, NIFTY/SENSEX options only, every decision checked by the Trader B validator (`algo/comp/trader_b.py`). |
| Fund | **Rs 25,271.35** from 14 Dec 2026 (reset from Rs 57,297; loss caps 5% = Rs 1,264 a trade, 10% = Rs 2,527 a day) | **Rs 25,271.35** from 14 Dec 2026 |
| In the competition | Trader A (only its NIFTY/SENSEX option signals count) | Trader B |

Gemini is not a system here (switched off). Older names in the files ("live system", "Playbook", "Trader A") all mean ATLAS.

**Playbook v1** (see `results/PLAYBOOK.md`): expiry-day iron condor on calm days + afternoon-trend option on
expiry day / the day before. Paper results: `results/paper_log.md` and `results/paper_trades.json`.

## Daily Kite login (every trading day you want signals / option data)
1. Open `https://kite.zerodha.com/connect/login?v=3&api_key=YOUR_API_KEY` and log in (before 9:15).
2. You land on a "can't be reached" page - copy the **whole link** from the address bar (has `request_token=`).
3. GitHub -> this repository -> **Actions -> login -> Run workflow**, paste the link, Run. (Within 2-3 minutes.)

## Telegram (optional, for instant signals)
Repository **Settings -> Secrets and variables -> Actions**: add `TELEGRAM_BOT_TOKEN` (from @BotFather `/newbot`)
and `TELEGRAM_CHAT_ID` (send your bot a message, then open `https://api.telegram.org/bot<TOKEN>/getUpdates`
and copy `chat.id`). Without them, everything is still written to `results/paper_log.md`.

## Research
- `python -m algo.download "<login link>"` - index history from Kite (Actions -> download)
- `python -m algo.realtest` - expiry selling on real NSE prices, walk-forward
- `python -m algo.directional` - 9 directional ideas on real index candles
- `python -m algo.optconv` - those signals as option trades (smile model fitted on real prices)
