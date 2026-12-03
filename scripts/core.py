"""Gemeinsame Logik für das Paper-Trading-Journal (nur Spielgeld).

Alle Beträge im Konto in CHF. Kurse in USD, Umrechnung mit USD/CHF aus data/prices.json.
"""
import json, os, datetime as dt
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
ZH = ZoneInfo("Europe/Zurich")
NY = ZoneInfo("America/New_York")

CRYPTO = {"BTC", "ETH"}
STOCKS = {"AAPL", "TSLA", "SPY", "QQQ"}
SYMBOLS = ["BTC", "ETH", "AAPL", "TSLA", "SPY"]

MAX_POS = 3
MAX_POS_SHARE = 0.40
MAX_RISK = 0.015


def now_iso():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def load(name, default):
    p = os.path.join(DATA, name + ".json")
    if not os.path.exists(p):
        return default
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def save(name, obj):
    p = os.path.join(DATA, name + ".json")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(p + ".tmp", p)


def r2(x):
    return round(float(x), 2)


def fx_now(prices):
    fx = prices.get("fx", {}).get("USDCHF")
    if not fx:
        raise SystemExit("Kein USD/CHF-Kurs in data/prices.json – kein Trade möglich.")
    return float(fx)


def last_price(prices, sym):
    m = prices.get("markets", {}).get(sym)
    if not m or not m.get("price"):
        raise SystemExit(f"Kein aktueller Kurs für {sym} in data/prices.json.")
    return float(m["price"])


def fee_chf(sym, notional_usd, fx):
    """Gebühr pro Seite in CHF gemäss Gebühren-Modell."""
    if sym in CRYPTO:
        return notional_usd * (0.001 + 0.0005) * fx
    return (1.0 + notional_usd * 0.0005) * fx


def position_value(p, price, fx):
    """Wert einer offenen Position in CHF (für equity)."""
    if p["side"] == "Long":
        return p["qty"] * price * fx
    return p["marginChf"] + p["qty"] * (p["entry"] - price) * fx


def equity(account, positions, prices):
    fx = fx_now(prices)
    total = account["cash"]
    for p in positions:
        try:
            total += position_value(p, last_price(prices, p["symbol"]), fx)
        except SystemExit:
            total += p.get("sizeChf", 0)
    return r2(total)


def close_position(p, exit_price, reason, prices, lesson=""):
    """Schliesst Position, gibt (cash_delta, trade) zurück."""
    fx = fx_now(prices)
    notional = p["qty"] * exit_price
    exit_fee = fee_chf(p["symbol"], notional, fx)
    if p["side"] == "Long":
        cash_delta = notional * fx - exit_fee
        gross = (exit_price - p["entry"]) * p["qty"] * fx
    else:
        gross = (p["entry"] - exit_price) * p["qty"] * fx
        cash_delta = p["marginChf"] + gross - exit_fee
    fees = p["entryFee"] + exit_fee
    pnl = gross - fees
    trade = {
        "id": p["id"], "symbol": p["symbol"], "side": p["side"], "strategy": p["strategy"],
        "qty": p["qty"], "entry": p["entry"], "exit": round(exit_price, 4),
        "entryTime": p["entryTime"], "exitTime": now_iso(),
        "fees": r2(fees), "pnl": r2(pnl), "pnlPct": round(pnl / p["sizeChf"] * 100, 2),
        "reason": p["reason"], "exitReason": reason, "lesson": lesson,
    }
    return cash_delta, trade


def zh_now():
    return dt.datetime.now(ZH)


def us_session(t=None):
    """'pre', 'open', 'closing' (ab 15:50 NY), 'closed'."""
    t = (t or dt.datetime.now(dt.timezone.utc)).astimezone(NY)
    if t.weekday() >= 5:
        return "closed"
    hm = t.hour * 60 + t.minute
    if hm < 9 * 60 + 30:
        return "pre"
    if hm < 15 * 60 + 50:
        return "open"
    if hm < 16 * 60 + 15:
        return "closing"
    return "closed"
