# 📈 Stock Market Analyser

A quick, beautiful **live** stock market analyser — top gainers, top losers,
market breadth and sparklines at a glance, across 8 markets.
**No sign-up, no API key.**

## ▶ Watch the tutorial



https://github.com/user-attachments/assets/643c0d4e-1df1-4e0e-b8d6-beeb5732e677



## Features

- **Top Gainers & Top Losers** — ranked cards with % change bars
- **NIFTY 50 / SENSEX** header chips
- **Market breadth** — advancing vs declining bar
- **Market selector** — pick your market, gainers/losers recompute instantly:
  - 🇮🇳 **NSE** — 40 large-caps (Reliance, TCS, HDFC Bank, Infosys, SBI, …)
  - 🇮🇳 **BSE** — same 40 large-caps on BSE
  - 📊 **NIFTY** — 12 sector indices (Bank, IT, Auto, Pharma, Metal, VIX, …)
  - 📊 **SENSEX** — 20 SENSEX constituents on BSE
  - 💱 **Forex** — 12 pairs (USD/INR, EUR/INR, EUR/USD, GBP/USD, …)
  - 🇺🇸 **US Stocks** — 20 names (Apple, NVIDIA, Tesla, Microsoft, …)
  - ₿ **Crypto** — 12 coins (BTC, ETH, SOL, XRP, DOGE, …)
  - 🛢️ **Commodities** — 12 futures (Gold, Silver, Crude Oil, Natural Gas, …)
- **Search** by symbol or company, **sector filter** (Banking, IT, Auto, Pharma, …)
- **Gainers / Losers / All** tabs + sortable table columns
- **Sparkline charts** (last 5 days) drawn on canvas for every stock
- **Live delayed data** from the Yahoo Finance chart API — no key needed
- **Graceful fallback**: if the live fetch is blocked (CORS/offline), clearly
  labelled **demo data** is shown instead, so the UI always works
- **Live auto-refresh every 5 seconds** (selected market only, staggered
  batches to avoid rate limits; last data is kept if a refresh fails)
- Pulsing **LIVE badge**, last-updated clock, next-refresh countdown
- **Market open/closed indicator** per market timezone (IST / US Eastern / 24×7 crypto)
- Dark modern UI, fully responsive, single HTML file

## Web version

Just open `index.html` in any browser — that's it.

> Note: some browsers block direct Yahoo Finance requests (CORS). In that case
> the page shows a **⚠ DEMO DATA** badge with sample prices. The Python CLI
> below always fetches live data.

## Python CLI

No dependencies — pure standard library (Python 3.8+).

```bash
python3 stock_analyser.py                       # NSE, top 10 gainers + losers
python3 stock_analyser.py --market forex        # forex | bse | nifty | sensex
python3 stock_analyser.py --market crypto --top 5
python3 stock_analyser.py --market us --all     # full list sorted by % change
python3 stock_analyser.py --watch 5             # live refresh every 5 seconds
python3 stock_analyser.py --demo                # force demo data (offline)
```

Example output:

```
📈 STOCK MARKET ANALYSER — NSE Large-Caps
LIVE (delayed, Yahoo Finance) · 40 stocks · Updated 20 Dec 2026, 09:15:00 AM
  NIFTY 50     24,315.60  +0.42%
  SENSEX       79,842.10  +0.38%

Market breadth: ▲ 27 advancing · 0 flat · ▼ 13 declining

▲ TOP 10 GAINERS
#   SYMBOL           PRICE Rs     CHANGE    % CHG     VOLUME  MOVE
...
```

## How it works

Quotes come from Yahoo Finance's public chart endpoint
(`query1.finance.yahoo.com/v8/finance/chart/<SYMBOL>.NS`), which needs no
API key. % change is calculated against the previous close.

> **Honest note on "live":** free Yahoo Finance data for **NSE/BSE may be
> delayed ~15 minutes**. Forex and crypto are near real-time. The page
> refreshes every 5 seconds, but the underlying exchange data can lag.

## Disclaimer

For information and education only — **not investment advice**. Prices may be
delayed or inaccurate; verify before making any financial decision.

## Support

If this tool helped you, consider supporting development:
**[Donate via GitHub Sponsors ❤️](https://github.com/sponsors/CodyGuyIND)**

## License

[MIT](LICENSE) — free to use, copy and modify.
