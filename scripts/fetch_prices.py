"""Freeze closing prices on FREEZE_DATE and compute market data + a preview of multiples.

Output: data/clean/market.json and adds 'market' to each company in financials.json
"""
import json
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
FIN = ROOT / "data" / "clean" / "financials.json"
OUT = ROOT / "data" / "clean" / "market.json"
FREEZE_DATE = "2026-12-04"


def close_on(tk, day):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{tk}?range=1mo&interval=1d"
    r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
    res = r.json()["chart"]["result"][0]
    for ts, c in zip(res["timestamp"], res["indicators"]["quote"][0]["close"]):
        d = datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d")
        if d == day:
            return round(c, 2)
    raise ValueError(f"{tk}: no close on {day}")


def main():
    fin = json.loads(FIN.read_text())
    market = {"freeze_date": FREEZE_DATE, "source": "Yahoo Finance daily close", "prices": {}}
    print(f"{'tk':5} {'price':>8} {'mcap$M':>8} {'EV$M':>8} {'EV/Rev':>7} {'EV/EBITDA':>9} {'P/E':>7}")
    for tk, c in fin["companies"].items():
        p = close_on(tk, FREEZE_DATE)
        b, l = c["balance"], c["ltm"]
        mcap = p * b["shares_outstanding"]
        ev = mcap + b["total_debt"] - b["cash_and_equivalents"]
        c["market"] = {"price": p, "price_date": FREEZE_DATE, "market_cap": mcap, "enterprise_value": ev}
        market["prices"][tk] = p
        ev_ebitda = ev / l["ebitda"] if l["ebitda"] and l["ebitda"] > 0 else None
        pe = mcap / l["net_income"] if l["net_income"] and l["net_income"] > 0 else None
        f = lambda v, n=1: "NM" if v is None else f"{v:.{n}f}"
        print(f"{tk:5} {p:8.2f} {mcap/1e6:8,.0f} {ev/1e6:8,.0f} {ev/l['revenue']:7.1f} {f(ev_ebitda):>9} {f(pe):>7}")
    FIN.write_text(json.dumps(fin, indent=1))
    OUT.write_text(json.dumps(market, indent=1))


if __name__ == "__main__":
    main()
