"""Optimiertes Swing-Konto (Spielgeld, 1'000 CHF, ohne Claude).
Strategie (gefunden mit Training 2015–2022, geprüft 2023–2026): Donchian-Ausbruch 55/10 mit 200-Tage-Filter.
- Kauf, wenn der Tagesschluss über dem Hoch der letzten 55 Tage UND über dem 200-Tage-Durchschnitt liegt.
- Verkauf, wenn der Tagesschluss unter dem Tief der letzten 10 Tage liegt.
- Max. 2 Positionen, je die Hälfte des Kontos. Nur Long. Ausführung zum Eröffnungskurs am nächsten Handelstag.
signals(): täglich nach US-Börsenschluss (trading-lab.yml). fill(): im 15-Min-Lauf nach Börseneröffnung (tick.py).
"""
import json, os, sys, time, urllib.request, datetime as dt
sys.path.insert(0, os.path.dirname(__file__))
import core

SYMS = {"SPY": "SPY", "QQQ": "QQQ", "AAPL": "AAPL", "TSLA": "TSLA", "BTC": "BTC-USD", "ETH": "ETH-USD"}
N_IN, N_OUT, MAXPOS = 55, 10, 2
UA = {"User-Agent": "Mozilla/5.0 (paper-trading-journal)"}


def get(url):
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                return json.loads(r.read().decode())
        except Exception as e:
            err = e; time.sleep(2 + 3 * i)
    raise err


def daily(t):
    j = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?interval=1d&range=2y")["chart"]["result"][0]
    q = j["indicators"]["quote"][0]
    return [(ts, q["open"][i], q["high"][i], q["low"][i], q["close"][i]) for i, ts in enumerate(j["timestamp"]) if q["close"][i] is not None]


def load():
    acc = core.load("swing/account", None) or {"startCapital": 1000, "cash": 1000.0, "equity": 1000.0, "currency": "CHF", "updatedAt": core.now_iso()}
    return acc, core.load("swing/positions", []), core.load("swing/trades", []), core.load("swing/pending", [])


def signals():
    acc, pos, trades, pend = load()
    held = {p["symbol"] for p in pos}
    out, info = [], {}
    for sym, t in SYMS.items():
        try:
            b = daily(t)
        except Exception as e:
            info[sym] = f"Fehler: {e}"; continue
        # angefangenen Tag weglassen (nur bei Aktien während der Börse relevant)
        c = [x[4] for x in b]; h = [x[2] for x in b]; l = [x[3] for x in b]
        if len(c) < 201:
            continue
        sma200 = sum(c[-200:]) / 200
        hi, lo = max(h[-N_IN - 1:-1]), min(l[-N_OUT - 1:-1])
        info[sym] = {"close": round(c[-1], 2), "hoch55": round(hi, 2), "tief10": round(lo, 2), "sma200": round(sma200, 2),
                     "datum": dt.datetime.fromtimestamp(b[-1][0], dt.timezone.utc).date().isoformat()}
        if sym in held and c[-1] < lo:
            out.append({"symbol": sym, "action": "Verkauf", "reason": f"Schluss {c[-1]:.2f} unter dem 10-Tage-Tief {lo:.2f}"})
        elif sym not in held and c[-1] > hi and c[-1] > sma200:
            out.append({"symbol": sym, "action": "Kauf", "reason": f"Schluss {c[-1]:.2f} über dem 55-Tage-Hoch {hi:.2f} und über dem 200-Tage-Schnitt {sma200:.2f}"})
    # Verkäufe zuerst, dann Käufe bis max. 2 Positionen (stärkster Ausbruch zuerst)
    sells = [o for o in out if o["action"] == "Verkauf"]
    free = MAXPOS - len(pos) + len(sells)
    buys = sorted([o for o in out if o["action"] == "Kauf"], key=lambda o: -(info[o["symbol"]]["close"] / info[o["symbol"]]["hoch55"]))[:max(0, free)]
    pend = sells + buys
    created = dt.datetime.now(core.NY).date().isoformat()
    for o in pend:
        o["created"] = created  # erst am nächsten Handelstag ausführen (kein Blick zurück)
    core.save("swing/pending", pend)
    core.save("swing/signals", {"updatedAt": core.now_iso(), "markets": info})
    print("Swing-Signale:", pend)


def fill(prices):
    """Offene Aufträge zum Eröffnungskurs ausführen, Kontowert rechnen."""
    acc, pos, trades, pend = load()
    fx = prices.get("fx", {}).get("USDCHF")
    if not fx:
        return
    session = prices.get("session")
    mk = prices.get("markets", {})

    def today_open(sym):
        m = mk.get(sym)
        if not m or not m.get("candles"):
            return None
        import lab
        days = lab.split_days(m["candles"], partial=True)
        if not days:
            return None
        d = max(days)
        if d != dt.datetime.now(lab.NY).date().isoformat():
            return None
        return days[d][0][1]

    left = []
    if pend and session in ("open", "closing"):
        today_ny = dt.datetime.now(core.NY).date().isoformat()
        for o in pend:
            if o.get("created", "") >= today_ny:
                left.append(o); continue
            px = today_open(o["symbol"])
            if px is None:
                left.append(o); continue
            if o["action"] == "Verkauf":
                p = next((x for x in pos if x["symbol"] == o["symbol"]), None)
                if not p:
                    continue
                qty = p["qty"]; notional = qty * px
                fee = core.fee_chf(o["symbol"], notional, fx)
                gross = (px - p["entry"]) * qty * fx
                acc["cash"] = core.r2(acc["cash"] + notional * fx - fee)
                pnl = gross - fee - p["entryFee"]
                trades.append({"symbol": p["symbol"], "entry": p["entry"], "exit": round(px, 4), "entryTime": p["entryTime"], "exitTime": core.now_iso(),
                               "qty": qty, "fees": core.r2(fee + p["entryFee"]), "pnl": core.r2(pnl), "pnlPct": round(pnl / p["sizeChf"] * 100, 2),
                               "reason": p["reason"], "exitReason": o["reason"]})
                pos = [x for x in pos if x["symbol"] != o["symbol"]]
            else:
                if len(pos) >= MAXPOS:
                    continue
                eq = core.equity(acc, pos, prices) if pos else acc["cash"]
                size = min(eq / MAXPOS, acc["cash"] * 0.995)
                fee = core.fee_chf(o["symbol"], size / fx, fx)
                qty = round((size - fee) / (px * fx), 6)
                acc["cash"] = core.r2(acc["cash"] - qty * px * fx - fee)
                pos.append({"symbol": o["symbol"], "side": "Long", "qty": qty, "entry": round(px, 4), "sizeChf": core.r2(qty * px * fx),
                            "entryFee": core.r2(fee), "entryTime": core.now_iso(), "reason": o["reason"], "marginChf": 0})
        core.save("swing/pending", left)
    vals = 0.0
    for p in pos:
        m = mk.get(p["symbol"])
        vals += p["qty"] * (m["price"] if m else p["entry"]) * fx
    acc["equity"] = core.r2(acc["cash"] + vals); acc["updatedAt"] = core.now_iso()
    core.save("swing/account", acc); core.save("swing/positions", pos); core.save("swing/trades", trades)
    eq = core.load("swing/equity", [])
    if not eq or eq[-1]["t"][:10] != acc["updatedAt"][:10]:
        eq.append({"t": acc["updatedAt"], "equity": acc["equity"]})
    else:
        eq[-1] = {"t": acc["updatedAt"], "equity": acc["equity"]}
    core.save("swing/equity", eq[-2000:])


if __name__ == "__main__":
    signals()
