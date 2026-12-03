"""Läuft täglich nach Börsenschluss in GitHub Actions (und manuell):
holt 60 Tage 5-Min-Kerzen, testet alle Strategien, schreibt data/lab/results.json,
data/lab/context.json (für den Live-Test morgen) und ergänzt data/lab/live_trades.json.
"""
import json, os, sys, time, urllib.request, datetime as dt
sys.path.insert(0, os.path.dirname(__file__))
import lab, core

LIVE_START = "2026-12-02"
UA = {"User-Agent": "Mozilla/5.0 (paper-trading-journal)"}
OUT = os.path.join(core.DATA, "lab")
os.makedirs(OUT, exist_ok=True)


def get(url):
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                return json.loads(r.read().decode())
        except Exception as e:
            err = e; time.sleep(2 + 3 * i)
    raise err


def yahoo(sym):
    j = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?interval=5m&range=60d")["chart"]["result"][0]
    q = j["indicators"]["quote"][0]
    out = []
    for i, ts in enumerate(j.get("timestamp") or []):
        row = [q[k][i] for k in ("open", "high", "low", "close", "volume")]
        if None not in row[:4]:
            out.append([int(ts)] + row[:4] + [row[4] or 0])
    return out


def coinbase(sym, days=62):
    end = int(time.time()) // 300 * 300
    start = end - days * 86400
    out, t = [], start
    while t < end:
        t2 = min(t + 300 * 300, end)
        a = dt.datetime.fromtimestamp(t, dt.timezone.utc).isoformat()
        b = dt.datetime.fromtimestamp(t2, dt.timezone.utc).isoformat()
        rows = get(f"https://api.exchange.coinbase.com/products/{sym}-USD/candles?granularity=300&start={a}&end={b}")
        out += [[int(r[0]), r[3], r[2], r[1], r[4], r[5]] for r in rows]
        t = t2
        time.sleep(0.25)
    return sorted({r[0]: r for r in out}.values())


def main():
    fx = core.load("prices", {}).get("fx", {}).get("USDCHF") or 0.85
    data, errors = {}, []
    for s in ("AAPL", "TSLA", "SPY"):
        try: data[s] = lab.split_days(yahoo(s))
        except Exception as e: errors.append(f"{s}: {e}")
    for s in ("BTC", "ETH"):
        try: data[s] = lab.split_days(coinbase(s))
        except Exception as e: errors.append(f"{s}: {e}")
    trades = {sid: [] for sid in lab.STRAT_IDS}
    context = {}
    today_ny = dt.datetime.now(lab.NY).date().isoformat()
    session_done = lab.NY and dt.datetime.now(lab.NY).hour * 60 + dt.datetime.now(lab.NY).minute >= 16 * 60 + 5
    for sym, days in data.items():
        dates = list(days)
        if dates and dates[-1] == today_ny and not session_done:
            dates = dates[:-1]          # angefangenen Tag nicht werten
        for d in dates:
            ctx = lab.day_context(sym, days, d)
            if not ctx:
                continue
            for sid in lab.STRAT_IDS:
                trades[sid] += [t for t in lab.run_day(sid, sym, d, days[d], ctx, fx) if not t.get("open")]
        context[sym] = lab.day_context(sym, {d: days[d] for d in dates}, "9999-12-31")
        context[sym]["lastDate"] = dates[-1] if dates else None
    # Live-Trades (ab Start, nach festen Regeln = echter Vorwärtstest) dauerhaft sammeln
    live_path = os.path.join(OUT, "live_trades.json")
    live = json.load(open(live_path)) if os.path.exists(live_path) else []
    seen = {(t["s"], t["m"], t["d"], t["t0"]) for t in live}
    for sid, ts in trades.items():
        for t in ts:
            if t["d"] >= LIVE_START and (t["s"], t["m"], t["d"], t["t0"]) not in seen:
                live.append(t); seen.add((t["s"], t["m"], t["d"], t["t0"]))
    json.dump(live, open(live_path, "w"), separators=(",", ":"))
    res = {"updatedAt": core.now_iso(), "liveStart": LIVE_START, "fx": fx, "errors": errors,
           "period": {s: [min(d), max(d), len(d)] for s, d in data.items() if d}, "strategies": []}
    for sid, name, typ, desc in lab.STRATS:
        bt = lab.stats(trades[sid])
        gross_tr = [dict(t, pnl=t["gross"], fees=0.0) for t in trades[sid]]
        bf = lab.stats(gross_tr)
        bf.pop("curve", None)
        lv = lab.stats([t for t in live if t["s"] == sid], boot=500)
        lv.pop("curve", None)
        res["strategies"].append({"id": sid, "name": name, "type": typ, "desc": desc, "backtest": bt, "beforeFees": bf, "live": lv})
    rank = sorted(res["strategies"], key=lambda x: (x["backtest"].get("score") is not None, x["backtest"].get("score") or 0, x["backtest"].get("net", -1e9)), reverse=True)
    res["ranking"] = [x["id"] for x in rank]
    rank_bf = sorted(res["strategies"], key=lambda x: (x["beforeFees"].get("score") or 0, x["beforeFees"].get("net", -1e9)), reverse=True)
    res["rankingBeforeFees"] = [x["id"] for x in rank_bf]
    json.dump(res, open(os.path.join(OUT, "results.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    json.dump(context, open(os.path.join(OUT, "context.json"), "w"), separators=(",", ":"))
    try:
        import challenge
        done = {sym: {d: days[d] for d in days if d != today_ny or session_done} for sym, days in data.items()}
        challenge.finalize(done, fx)
        import challenge_opt
        asof = max(d for v in done.values() for d in v)
        challenge_opt.reoptimize(done, fx, asof)
    except Exception as e:
        print("Challenge: Fehler", e)
    for x in rank_bf:
        b = x["beforeFees"]
        print(f"{x['id']:3} {x['name'][:34]:34} n={b.get('n',0):4} win={b.get('win','-')} pf={b.get('pf','-')} net={b.get('net','-')} p={b.get('p','-')} score={b.get('score')}")
    print("Fehler:", errors)


if __name__ == "__main__":
    main()
    try:
        import swing
        swing.signals()
    except Exception as e:
        print("Swing-Signale: Fehler", e)
