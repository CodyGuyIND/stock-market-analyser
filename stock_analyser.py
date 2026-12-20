#!/usr/bin/env python3
"""
Stock Market Analyser — top gainers & losers across markets, in your terminal.

Markets: NSE, BSE, NIFTY (sector indices), SENSEX (constituents),
Forex, US Stocks, Crypto, Commodities.

Fetches delayed quotes from the Yahoo Finance chart API (no API key needed)
and prints NIFTY/SENSEX header, market breadth, and top gainers/losers.
If the live fetch fails (offline / blocked), clearly-labelled demo data
is shown instead so the tool always runs.

Usage:
    python3 stock_analyser.py                     # NSE, top 10 each
    python3 stock_analyser.py --market forex      # forex pairs
    python3 stock_analyser.py --market crypto --top 5
    python3 stock_analyser.py --market us --all
    python3 stock_analyser.py --watch 5           # refresh every 5 seconds
    python3 stock_analyser.py --demo              # force demo data
    python3 stock_analyser.py --no-advisor        # hide Trade Advisor signals

Note: free Yahoo data for NSE/BSE may be delayed ~15 minutes.
For information only — not investment advice.
"""
import argparse
import json
import random
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

# (display symbol, name, group/sector) — Yahoo ticker added per market
INDIA_STOCKS = [
    ("RELIANCE", "Reliance Industries", "Energy"),
    ("TCS", "Tata Consultancy Services", "IT"),
    ("HDFCBANK", "HDFC Bank", "Banking"),
    ("ICICIBANK", "ICICI Bank", "Banking"),
    ("INFY", "Infosys", "IT"),
    ("SBIN", "State Bank of India", "Banking"),
    ("BHARTIARTL", "Bharti Airtel", "Telecom"),
    ("ITC", "ITC", "FMCG"),
    ("LT", "Larsen & Toubro", "Infrastructure"),
    ("KOTAKBANK", "Kotak Mahindra Bank", "Banking"),
    ("HINDUNILVR", "Hindustan Unilever", "FMCG"),
    ("AXISBANK", "Axis Bank", "Banking"),
    ("BAJFINANCE", "Bajaj Finance", "Finance"),
    ("MARUTI", "Maruti Suzuki", "Auto"),
    ("SUNPHARMA", "Sun Pharmaceutical", "Pharma"),
    ("TITAN", "Titan Company", "Consumer"),
    ("ONGC", "Oil & Natural Gas Corp", "Energy"),
    ("NTPC", "NTPC", "Power"),
    ("POWERGRID", "Power Grid Corp", "Power"),
    ("ULTRACEMCO", "UltraTech Cement", "Cement"),
    ("WIPRO", "Wipro", "IT"),
    ("HCLTECH", "HCL Technologies", "IT"),
    ("TECHM", "Tech Mahindra", "IT"),
    ("ADANIENT", "Adani Enterprises", "Conglomerate"),
    ("ADANIPORTS", "Adani Ports & SEZ", "Infrastructure"),
    ("COALINDIA", "Coal India", "Mining"),
    ("TATASTEEL", "Tata Steel", "Metals"),
    ("JSWSTEEL", "JSW Steel", "Metals"),
    ("HINDALCO", "Hindalco Industries", "Metals"),
    ("TMPV", "Tata Motors Passenger Vehicles", "Auto"),
    ("M&M", "Mahindra & Mahindra", "Auto"),
    ("BAJAJ-AUTO", "Bajaj Auto", "Auto"),
    ("EICHERMOT", "Eicher Motors", "Auto"),
    ("HEROMOTOCO", "Hero MotoCorp", "Auto"),
    ("ASIANPAINT", "Asian Paints", "Consumer"),
    ("NESTLEIND", "Nestle India", "FMCG"),
    ("DRREDDY", "Dr Reddy's Laboratories", "Pharma"),
    ("CIPLA", "Cipla", "Pharma"),
    ("APOLLOHOSP", "Apollo Hospitals", "Healthcare"),
    ("INDUSINDBK", "IndusInd Bank", "Banking"),
]

# Each entry: (display, name, group, yahoo_ticker)
def _india(suffix, stocks=INDIA_STOCKS):
    return [(s, n, g, s + suffix) for s, n, g in stocks]

MARKETS = {
    "nse": {
        "label": "NSE (India)", "currency": "Rs", "decimals": 2,
        "symbols": _india(".NS"),
    },
    "bse": {
        "label": "BSE (India)", "currency": "Rs", "decimals": 2,
        "symbols": _india(".BO"),
    },
    "nifty": {
        "label": "NIFTY Indices", "currency": "pts", "decimals": 2,
        "symbols": [
            ("NIFTY 50", "NIFTY 50 Index", "Broad", "^NSEI"),
            ("NIFTY BANK", "NIFTY Bank Index", "Banking", "^NSEBANK"),
            ("NIFTY IT", "NIFTY IT Index", "IT", "^CNXIT"),
            ("NIFTY AUTO", "NIFTY Auto Index", "Auto", "^CNXAUTO"),
            ("NIFTY PHARMA", "NIFTY Pharma Index", "Pharma", "^CNXPHARMA"),
            ("NIFTY FMCG", "NIFTY FMCG Index", "FMCG", "^CNXFMCG"),
            ("NIFTY METAL", "NIFTY Metal Index", "Metals", "^CNXMETAL"),
            ("NIFTY ENERGY", "NIFTY Energy Index", "Energy", "^CNXENERGY"),
            ("NIFTY REALTY", "NIFTY Realty Index", "Realty", "^CNXREALTY"),
            ("NIFTY PSU BANK", "NIFTY PSU Bank Index", "Banking", "^CNXPSUBANK"),
            ("NIFTY MIDCAP", "NIFTY Midcap 50 Index", "Broad", "^NSEMDCP50"),
            ("INDIA VIX", "India Volatility Index", "Volatility", "^INDIAVIX"),
        ],
    },
    "sensex": {
        "label": "SENSEX Constituents (BSE)", "currency": "Rs", "decimals": 2,
        "symbols": _india(".BO", INDIA_STOCKS[:20]),
    },
    "forex": {
        "label": "Forex", "currency": "", "decimals": 4,
        "symbols": [
            ("USD/INR", "US Dollar / Indian Rupee", "INR Pairs", "USDINR=X"),
            ("EUR/INR", "Euro / Indian Rupee", "INR Pairs", "EURINR=X"),
            ("GBP/INR", "British Pound / Indian Rupee", "INR Pairs", "GBPINR=X"),
            ("JPY/INR", "Japanese Yen / Indian Rupee", "INR Pairs", "JPYINR=X"),
            ("EUR/USD", "Euro / US Dollar", "Majors", "EURUSD=X"),
            ("GBP/USD", "British Pound / US Dollar", "Majors", "GBPUSD=X"),
            ("USD/JPY", "US Dollar / Japanese Yen", "Majors", "USDJPY=X"),
            ("AUD/USD", "Australian Dollar / US Dollar", "Majors", "AUDUSD=X"),
            ("USD/CAD", "US Dollar / Canadian Dollar", "Majors", "USDCAD=X"),
            ("USD/CHF", "US Dollar / Swiss Franc", "Majors", "USDCHF=X"),
            ("NZD/USD", "New Zealand Dollar / US Dollar", "Majors", "NZDUSD=X"),
            ("USD/CNY", "US Dollar / Chinese Yuan", "Majors", "USDCNY=X"),
        ],
    },
    "us": {
        "label": "US Stocks", "currency": "$", "decimals": 2,
        "symbols": [
            (s, n, g, s) for s, n, g in [
                ("AAPL", "Apple", "Tech"), ("MSFT", "Microsoft", "Tech"),
                ("NVDA", "NVIDIA", "Tech"), ("AMZN", "Amazon", "Consumer"),
                ("GOOGL", "Alphabet (Google)", "Tech"), ("META", "Meta Platforms", "Tech"),
                ("TSLA", "Tesla", "Auto"), ("NFLX", "Netflix", "Media"),
                ("AMD", "AMD", "Tech"), ("INTC", "Intel", "Tech"),
                ("CRM", "Salesforce", "Tech"), ("ORCL", "Oracle", "Tech"),
                ("ADBE", "Adobe", "Tech"), ("PYPL", "PayPal", "Finance"),
                ("JPM", "JPMorgan Chase", "Banking"), ("V", "Visa", "Finance"),
                ("WMT", "Walmart", "Consumer"), ("DIS", "Walt Disney", "Media"),
                ("NKE", "Nike", "Consumer"), ("XOM", "Exxon Mobil", "Energy"),
            ]
        ],
    },
    "crypto": {
        "label": "Crypto", "currency": "$", "decimals": 2,
        "symbols": [
            ("BTC", "Bitcoin", "Major", "BTC-USD"),
            ("ETH", "Ethereum", "Major", "ETH-USD"),
            ("SOL", "Solana", "Layer 1", "SOL-USD"),
            ("XRP", "XRP", "Payments", "XRP-USD"),
            ("DOGE", "Dogecoin", "Meme", "DOGE-USD"),
            ("ADA", "Cardano", "Layer 1", "ADA-USD"),
            ("BNB", "BNB", "Exchange", "BNB-USD"),
            ("LTC", "Litecoin", "Payments", "LTC-USD"),
            ("LINK", "Chainlink", "Oracle", "LINK-USD"),
            ("AVAX", "Avalanche", "Layer 1", "AVAX-USD"),
            ("DOT", "Polkadot", "Layer 1", "DOT-USD"),
            ("NEAR", "NEAR Protocol", "Layer 1", "NEAR-USD"),
        ],
    },
    "commodities": {
        "label": "Commodities", "currency": "$", "decimals": 2,
        "symbols": [
            ("GOLD", "Gold Futures", "Metals", "GC=F"),
            ("SILVER", "Silver Futures", "Metals", "SI=F"),
            ("COPPER", "Copper Futures", "Metals", "HG=F"),
            ("PLATINUM", "Platinum Futures", "Metals", "PL=F"),
            ("CRUDE OIL", "WTI Crude Oil Futures", "Energy", "CL=F"),
            ("BRENT", "Brent Crude Futures", "Energy", "BZ=F"),
            ("NAT GAS", "Natural Gas Futures", "Energy", "NG=F"),
            ("CORN", "Corn Futures", "Agri", "ZC=F"),
            ("WHEAT", "Wheat Futures", "Agri", "ZW=F"),
            ("SOYBEAN", "Soybean Futures", "Agri", "ZS=F"),
            ("COFFEE", "Coffee Futures", "Agri", "KC=F"),
            ("COCOA", "Cocoa Futures", "Agri", "CC=F"),
        ],
    },
}
INDICES = [("^NSEI", "NIFTY 50"), ("^BSESN", "SENSEX")]

GREEN, RED, DIM, BOLD, RESET = "\033[92m", "\033[91m", "\033[2m", "\033[1m", "\033[0m"
USE_COLOR = sys.stdout.isatty()


def c(text, color):
    return f"{color}{text}{RESET}" if USE_COLOR else text


def fetch_chart(yahoo_symbol, timeout=10):
    """One quote from Yahoo Finance chart API. Returns dict or raises."""
    url = (
        "https://query1.finance.yahoo.com/v8/finance/chart/"
        + urllib.request.quote(yahoo_symbol)
        + "?range=1d&interval=5m"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.load(resp)
    result = data["chart"]["result"][0]
    meta = result["meta"]
    quote = result.get("indicators", {}).get("quote", [{}])[0]
    closes, volumes = [], []
    for i, v in enumerate(quote.get("close", [])):
        if isinstance(v, (int, float)):
            closes.append(v)
            vol = quote.get("volume", [])
            volumes.append(vol[i] if i < len(vol) and isinstance(vol[i], (int, float)) else 0)
    price = meta["regularMarketPrice"]
    prev = meta.get("chartPreviousClose") or meta.get("previousClose") or (
        closes[-2] if len(closes) > 1 else price
    )
    return {
        "price": price,
        "prev": prev,
        "change": price - prev,
        "pct": (price - prev) / prev * 100 if prev else 0.0,
        "volume": meta.get("regularMarketVolume") or sum(volumes),
        "spark": closes or [prev, price],
        "volumes": volumes,
    }


def fetch_live(market_key):
    symbols = MARKETS[market_key]["symbols"]

    def job(entry):
        display, name, group, ticker = entry
        d = fetch_chart(ticker)
        return {"symbol": display, "name": name, "sector": group, **d}

    def safe(entry):
        try:
            return job(entry)
        except Exception:
            return None

    with ThreadPoolExecutor(max_workers=10) as pool:
        rows = [r for r in pool.map(safe, symbols) if r]
    if len(rows) < len(symbols) * 0.5:
        raise RuntimeError(f"too few live quotes ({len(rows)}/{len(symbols)})")

    indices = []
    for sym, label in INDICES:
        try:
            d = fetch_chart(sym)
            indices.append((label, d["price"], d["pct"]))
        except Exception:
            pass
    return rows, indices


def demo_data(market_key):
    rng = random.Random(datetime.now().strftime("%Y%m%d") + market_key)
    rows = []
    for display, name, group, _ticker in MARKETS[market_key]["symbols"]:
        base = 50 + (abs(hash(display)) % 5000)
        pct = rng.uniform(-4, 4)
        price = base * (1 + pct / 100)
        spark, volumes, walk = [], [], base
        for k in range(40):
            walk += (price - walk) * 0.08 * (0.5 + rng.random()) \
                + (rng.random() - 0.5) * base * 0.004
            spark.append(walk)
            volumes.append(int(rng.randint(20_000, 320_000)
                               * (1 + rng.random() * 2 if k > 36 else 1)))
        spark.append(price)
        volumes.append(rng.randint(50_000, 650_000))
        rows.append({
            "symbol": display, "name": name, "sector": group,
            "price": price, "prev": base, "change": price - base,
            "pct": pct, "volume": sum(volumes),
            "spark": spark, "volumes": volumes,
        })
    indices = [("NIFTY 50", 24315.6, 0.42), ("SENSEX", 79842.1, 0.38)]
    return rows, indices


def fmt_vol(v):
    if not v:
        return "-"
    if v >= 1e7:
        return f"{v / 1e7:.2f} Cr"
    if v >= 1e5:
        return f"{v / 1e5:.2f} L"
    return f"{int(v):,}"


def bar(pct, max_abs, width=18):
    filled = max(1, round(abs(pct) / max_abs * width)) if max_abs else 1
    return c("█" * filled, GREEN if pct >= 0 else RED)


def print_table(title, rows, max_abs, decimals, currency):
    print(c(f"\n{title}", BOLD))
    print(f"{'#':<4}{'SYMBOL':<16}{'PRICE':>14}{'CHANGE':>13}{'% CHG':>10}  {'VOLUME':>9}  MOVE")
    print("-" * 88)
    for i, r in enumerate(rows, 1):
        pct = r["pct"]
        color = GREEN if pct > 0 else RED if pct < 0 else DIM
        arrow = "▲" if pct > 0 else "▼" if pct < 0 else "■"
        price = f"{currency} {r['price']:,.{decimals}f}" if currency else f"{r['price']:,.{decimals}f}"
        print(
            f"{i:<4}{r['symbol']:<16}{price:>14}"
            f"{r['change']:>+13,.{decimals}f}"
            + c(f"{arrow} {pct:+.2f}%".rjust(10), color)
            + f"  {fmt_vol(r['volume']):>9}  {bar(pct, max_abs)}"
        )


# ---------------- Trade Advisor (educational signals) ----------------
def rsi_approx(closes, period=14):
    if not closes or len(closes) < 3:
        return None
    diffs = [closes[i] - closes[i - 1] for i in range(1, len(closes))][-period:]
    gain = sum(d for d in diffs if d > 0) / len(diffs)
    loss = -sum(d for d in diffs if d < 0) / len(diffs)
    if loss == 0:
        return 50.0 if gain == 0 else 100.0
    return 100 - 100 / (1 + gain / loss)


def advisor_signal(r):
    """Simple technical reading. Educational only — NOT financial advice."""
    closes = r.get("spark") or [r["prev"], r["price"]]
    vols = r.get("volumes") or []
    vol_sum = sum(vols[:len(closes)])
    vwap = (sum(c * v for c, v in zip(closes, vols)) / vol_sum
            if vol_sum > 0 else sum(closes) / len(closes))
    trend = (r["price"] - vwap) / vwap * 100 if vwap else 0.0
    rsi = rsi_approx(closes)
    back = closes[max(0, len(closes) - 7)] or closes[0]
    momentum = (r["price"] - back) / back * 100 if back else 0.0
    nz = [v for v in vols if v > 0]
    vol_spike = None
    if len(nz) > 4:
        avg = sum(nz[:-1]) / (len(nz) - 1)
        if avg > 0:
            vol_spike = nz[-1] / avg
    lo, hi = min(closes), max(closes)
    range_pct = (hi - lo) / lo * 100 if lo else 0.0

    score, reasons = 0, []
    if trend > 0.15:
        score += 1; reasons.append(f"Above VWAP ({trend:+.2f}%) — intraday trend up")
    elif trend < -0.15:
        score -= 1; reasons.append(f"Below VWAP ({trend:+.2f}%) — intraday trend down")
    else:
        reasons.append("Near VWAP — no clear intraday trend")
    if momentum > 0.3:
        score += 1; reasons.append(f"Momentum rising ({momentum:+.2f}% recent bars)")
    elif momentum < -0.3:
        score -= 1; reasons.append(f"Momentum falling ({momentum:+.2f}% recent bars)")
    if rsi is not None:
        if 50 <= rsi <= 70:
            score += 1; reasons.append(f"RSI {rsi:.0f} — healthy strength, not overbought")
        elif rsi > 75:
            score -= 2; reasons.append(f"RSI {rsi:.0f} — overbought, pullback risk high")
        elif rsi < 30:
            reasons.append(f"RSI {rsi:.0f} — oversold, bounce possible but falling-knife risk")
        elif rsi < 45:
            score -= 1; reasons.append(f"RSI {rsi:.0f} — weak momentum zone")
        else:
            reasons.append(f"RSI {rsi:.0f} — neutral")
    if vol_spike is not None:
        if vol_spike >= 1.8 and momentum > 0:
            score += 1; reasons.append(f"Volume spike {vol_spike:.1f}x rising — buyers active")
        elif vol_spike >= 1.8 and momentum < 0:
            score -= 1; reasons.append(f"Volume spike {vol_spike:.1f}x falling — sellers active")
        elif vol_spike < 0.6:
            reasons.append(f"Volume quiet ({vol_spike:.1f}x) — move may not sustain")
    if abs(r["pct"]) >= 5:
        score -= 1; reasons.append(f"Already moved {r['pct']:+.2f}% today — chasing is risky")

    label = ("BUY-ZONE (study)" if score >= 3
             else "AVOID" if score <= -1 else "WATCH")
    risk = (f"Risk: intraday range {range_pct:.2f}%"
            + (" — high volatility, small position / wide stop needed"
               if range_pct > 3 else "")
            + "; free data may be delayed. Educational, not a recommendation.")
    return {"label": label, "score": score, "reasons": reasons, "risk": risk,
            "trend": trend, "rsi": rsi, "momentum": momentum,
            "vol_spike": vol_spike}


def print_advisor(gainers, losers):
    print(c("\n🧭 TRADE ADVISOR — educational signals (top gainers & losers)", BOLD))
    print(c("⚠️  NOT financial advice. Simple technical readings (VWAP trend, "
            "RSI, momentum, volume) on possibly delayed free data — they can "
            "be wrong. Do your own research; use a stop-loss; risk only "
            "money you can afford to lose.", RED))
    for title, group in (("▲ Gainers", gainers[:5]), ("▼ Losers", losers[:5])):
        if not group:
            continue
        print(c(f"\n{title}", BOLD))
        for r in group:
            a = advisor_signal(r)
            color = GREEN if a["label"].startswith("BUY") else \
                RED if a["label"] == "AVOID" else DIM
            metrics = [f"VWAP {a['trend']:+.2f}%"]
            if a["rsi"] is not None:
                metrics.append(f"RSI {a['rsi']:.0f}")
            metrics.append(f"Mom {a['momentum']:+.2f}%")
            if a["vol_spike"] is not None:
                metrics.append(f"Vol {a['vol_spike']:.1f}x")
            metrics.append(f"Score {a['score']:+d}")
            print(f"  {r['symbol']:<14} {r['pct']:+6.2f}%  "
                  + c(f"[{a['label']}]", color) + "  " + " · ".join(metrics))
            for reason in a["reasons"]:
                print(f"      - {reason}")
            print(c(f"      {a['risk']}", DIM))


def run_once(market_key, top, show_all, force_demo, last_rows=None, advisor=True):
    """Fetch + print. On live failure with last_rows, keep last data."""
    market = MARKETS[market_key]
    if force_demo:
        rows, indices, mode = *demo_data(market_key), "DEMO"
    else:
        try:
            rows, indices = fetch_live(market_key)
            mode = "LIVE (Yahoo Finance, may be delayed ~15 min for NSE/BSE)"
        except Exception as e:
            if last_rows:
                print(c(f"Refresh failed ({e}) — keeping last data.", RED))
                return last_rows
            print(c(f"Live fetch failed ({e}) — showing DEMO data.", RED))
            rows, indices, mode = *demo_data(market_key), "DEMO"

    now = datetime.now().strftime("%d %b %Y, %I:%M:%S %p")
    print(c(f"\n📈 STOCK MARKET ANALYSER — {market['label']}", BOLD))
    print(f"{mode} · {len(rows)} symbols · Updated {now}")
    for label, price, pct in indices:
        print(f"  {label:<9} {price:>12,.2f}  " + c(f"{pct:+.2f}%", GREEN if pct >= 0 else RED))

    adv = sum(1 for r in rows if r["pct"] > 0.005)
    dec = sum(1 for r in rows if r["pct"] < -0.005)
    flat = len(rows) - adv - dec
    print("\nMarket breadth: " + c(f"▲ {adv} advancing", GREEN)
          + f" · {flat} flat · " + c(f"▼ {dec} declining", RED))

    rows_sorted = sorted(rows, key=lambda r: r["pct"], reverse=True)
    max_abs = max((abs(r["pct"]) for r in rows), default=0.01) or 0.01
    gainers = [r for r in rows_sorted if r["pct"] > 0][:top]
    losers = [r for r in reversed(rows_sorted) if r["pct"] < 0][:top]
    if gainers:
        print_table(f"▲ TOP {len(gainers)} GAINERS", gainers, max_abs,
                    market["decimals"], market["currency"])
    if losers:
        print_table(f"▼ TOP {len(losers)} LOSERS", losers, max_abs,
                    market["decimals"], market["currency"])
    if show_all:
        print_table("ALL (sorted by % change)", rows_sorted, max_abs,
                    market["decimals"], market["currency"])
    if advisor:
        print_advisor(gainers, losers)
    print(c("\nFor information only — not investment advice.", DIM))
    return rows


def main():
    ap = argparse.ArgumentParser(description="Top gainers & losers analyser")
    ap.add_argument("--market", choices=sorted(MARKETS), default="nse",
                    help="market to analyse (default: nse)")
    ap.add_argument("--top", type=int, default=10, help="rows per table (default 10)")
    ap.add_argument("--all", action="store_true", help="also print full sorted list")
    ap.add_argument("--demo", action="store_true", help="force demo data")
    ap.add_argument("--no-advisor", action="store_true",
                    help="hide Trade Advisor educational signals")
    ap.add_argument("--watch", type=int, metavar="SECONDS",
                    help="auto-refresh every N seconds (e.g. --watch 5)")
    args = ap.parse_args()

    if args.watch:
        last = None
        try:
            while True:
                last = run_once(args.market, args.top, args.all, args.demo, last,
                                advisor=not args.no_advisor)
                print(c(f"\nRefreshing in {args.watch}s… (Ctrl+C to stop)", DIM))
                time.sleep(args.watch)
        except KeyboardInterrupt:
            print("\nStopped.")
    else:
        run_once(args.market, args.top, args.all, args.demo,
                 advisor=not args.no_advisor)


if __name__ == "__main__":
    main()
