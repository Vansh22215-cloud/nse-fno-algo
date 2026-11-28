# NSE F&O algo

Signals only - it never places orders. Kite Connect is used read-only (login + historical data).

## Daily Kite login (needed for every download / live day)
1. Open `https://kite.zerodha.com/connect/login?v=3&api_key=YOUR_API_KEY` and log in.
2. Kite sends you to your redirect page; copy the **whole link** from the address bar
   (it contains `request_token=...`). The token works once and only for a few minutes.
3. GitHub -> this repository -> **Actions -> download -> Run workflow**, paste the link, Run.
