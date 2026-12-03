"""Läuft alle 15 Minuten in GitHub Actions (ohne Claude):
1. Kurse holen (Coinbase für Krypto, Yahoo für Aktien/SPY und USD/CHF)
2. Offene Positionen: Stop/Ziel erreicht? -> automatisch schliessen
3. Ab 15:50 New York (21:50 Zürich): alle Positionen schliessen (Daytrading)
4. Kontowert neu berechnen und in die Kurve eintragen
"""
import json, sys, time, urllib.request, datetime as dt
import core

UA = {"User-Agent": "Mozilla/5.0 (paper-trading-journal)"}


def get(url):
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
                return json.loads(r.read().decode())
        except Exception as e:
            err = e
            time.sleep(2 + i * 3)
    raise err


def crypto(sym):
    c = get(f"https://api.exchange.coinbase.com/products/{sym}-USD/candles?granularity=300")
    candles = sorted([[int(x[0]), x[3], x[2], x[1], x[4], x[5]] for x in c])[-300:]
    t = get(f"https://api.exchange.coinbase.com/products/{sym}-USD/ticker")
    return {"price": float(t["price"]), "time": core.now_iso(), "candles": candles, "source": "Coinbase"}


def yahoo(sym, rng="2d"):
    j = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?interval=5m&range={rng}")
    r = j["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    candles = []
    for i, ts in enumerate(r.get("timestamp") or []):
        o, h, l, c, v = (q[k][i] for k in ("open", "high", "low", "close", "volume"))
        if None not in (o, h, l, c):
            candles.append([int(ts), round(o, 4), round(h, 4), round(l, 4), round(c, 4), v or 0])
    meta = r["meta"]
    return {"price": float(meta["regularMarketPrice"]), "prevClose": meta.get("chartPreviousClose"),
            "time": core.now_iso(), "candles": candles, "source": "Yahoo Finance"}


def fetch_prices(old):
    prices = {"updatedAt": core.now_iso(), "session": core.us_session(), "fx": dict(old.get("fx", {})),
              "markets": dict(old.get("markets", {})), "errors": []}
    for s in ("BTC", "ETH"):
        try:
            prices["markets"][s] = crypto(s)
        except Exception as e:
            prices["errors"].append(f"{s}: {e}")
    for s in ("AAPL", "TSLA", "SPY", "QQQ"):
        try:
            prices["markets"][s] = yahoo(s)
        except Exception as e:
            prices["errors"].append(f"{s}: {e}")
    try:
        fx = yahoo("USDCHF=X", "1d")
        prices["fx"] = {"USDCHF": round(fx["price"], 5), "time": core.now_iso()}
    except Exception as e:
        prices["errors"].append(f"USDCHF: {e}")
    return prices


def hit(p, candles):
    """Erster Stop/Ziel-Treffer seit letzter Kontrolle. Beide in einer Kerze -> Stop (vorsichtig)."""
    since = p.get("lastChecked") or p["entryTime"]
    t0 = dt.datetime.fromisoformat(since.replace("Z", "+00:00")).timestamp()
    for ts, o, h, l, c, v in candles:
        if ts + 300 <= t0:
            continue
        if p["side"] == "Long":
            if l <= p["stop"]:
                return min(o, p["stop"]), "Stop erreicht"
            if h >= p["target"]:
                return max(o, p["target"]), "Ziel erreicht"
        else:
            if h >= p["stop"]:
                return max(o, p["stop"]), "Stop erreicht"
            if l <= p["target"]:
                return min(o, p["target"]), "Ziel erreicht"
    return None


def main():
    prices = fetch_prices(core.load("prices", {}))
    core.save("prices", prices)
    if "USDCHF" not in prices["fx"]:
        print("Kein USD/CHF – nur Kurse gespeichert.", prices["errors"])
        return
    account = core.load("account", None)
    positions = core.load("positions", [])
    trades = core.load("trades", [])
    runs = core.load("runs", [])
    closed = []
    keep = []
    session = prices["session"]
    for p in positions:
        m = prices["markets"].get(p["symbol"])
        if not m:
            keep.append(p); continue
        res = hit(p, m.get("candles", []))
        if res:
            price, why = res
            reason = f"{why} (automatische 15-Min-Kontrolle)"
        elif session in ("closing", "closed"):
            price, reason = m["price"], "Tagesschluss: Daytrading, nichts über Nacht (automatisch)"
        else:
            p["lastChecked"] = core.now_iso(); keep.append(p); continue
        delta, trade = core.close_position(p, price, reason, prices)
        account["cash"] = core.r2(account["cash"] + delta)
        trades.append(trade); closed.append(trade)
    account["equity"] = core.equity(account, keep, prices)
    account["updatedAt"] = core.now_iso()
    core.save("positions", keep)
    core.save("trades", trades)
    core.save("account", account)
    if session in ("open", "closing") or closed:
        eq = core.load("equity", [])
        eq.append({"t": core.now_iso(), "equity": account["equity"]})
        core.save("equity", eq[-3000:])
    if closed:
        txt = "\n".join(f"{t['symbol']} {t['side']} geschlossen zu {t['exit']}: {t['exitReason']}, Ergebnis {t['pnl']:+.2f} CHF" for t in closed)
        runs.append({"time": core.now_iso(), "title": f"Automatik: {len(closed)} Position(en) geschlossen", "summary": txt})
        core.save("runs", runs[-300:])
    print("OK", session, "equity", account["equity"], "geschlossen", len(closed), "Fehler", prices["errors"])


def lab_today(prices):
    """Strategie-Labor: heutiger Tag bis jetzt (Vorwärtstest live, gleiche Regeln wie der Backtest)."""
    import os, lab
    ctxs = core.load("lab/context", None)
    if not ctxs:
        return
    fx = prices["fx"].get("USDCHF") or 0.85
    out = {"updatedAt": core.now_iso(), "date": None, "strategies": {}}
    for sym, ctx in ctxs.items():
        m = prices["markets"].get(sym)
        if not m or not ctx:
            continue
        days = lab.split_days(m.get("candles", []), partial=True)
        if not days:
            continue
        d = max(days)
        if d == ctx.get("lastDate"):
            continue  # Tag schon im Backtest gewertet
        bars = days[d]
        out["date"] = d
        for sid in lab.STRAT_IDS:
            for t in lab.run_day(sid, sym, d, bars, ctx, fx):
                x = out["strategies"].setdefault(sid, {"n": 0, "pnl": 0.0, "open": 0})
                x["n"] += 1; x["pnl"] = round(x["pnl"] + t["pnl"], 2); x["open"] += 1 if t.get("open") else 0
    core.save("lab/today", out)


if __name__ == "__main__":
    main()
    try:
        lab_today(core.load("prices", {}))
    except Exception as e:
        print("Labor heute: Fehler", e)
    try:
        import challenge
        challenge.today(core.load("prices", {}))
    except Exception as e:
        print("Challenge: Fehler", e)
    try:
        import swing
        swing.fill(core.load("prices", {}))
    except Exception as e:
        print("Swing: Fehler", e)
