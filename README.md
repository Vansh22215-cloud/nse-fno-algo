# NSE F&O algo

Signals and paper trading only - it never places orders. Kite Connect is used read-only.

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
