"""Werkzeug für Claude: Trades eröffnen/schliessen, Lektionen, Lauf-Protokoll, Regeln, Wochenbericht.

Beispiele:
  python scripts/journal.py status
  python scripts/journal.py open --symbol AAPL --side Long --strategy "Opening-Range-Breakout" --stop 189.5 --target 192.8 --reason "..."
  python scripts/journal.py close --id t-... --reason "..." --lesson "..."
  python scripts/journal.py lesson --id t-... --text "..."      (Lektion für geschlossenen Trade)
  python scripts/journal.py learn --text "..."                  (allgemeine Lektion)
  python scripts/journal.py log --title "..." --summary "..."
  python scripts/journal.py stats [--days 7]
  python scripts/journal.py rules --file neue_regeln.json
  python scripts/journal.py report --week 2026-W49 --pnl -3.2 --file bericht.txt
Einstiegs-/Ausstiegskurs ist immer der letzte echte Kurs aus data/prices.json (keine erfundenen Kurse).
"""
import argparse, json, sys, datetime as dt
import core


def latest(prices, sym):
    m = prices["markets"].get(sym) or {}
    age = (dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(m.get("time", "2000-01-01T00:00:00Z").replace("Z", "+00:00"))).total_seconds()
    if age > 40 * 60:
        sys.exit(f"Kurs für {sym} ist {int(age/60)} Min. alt – zu alt zum Handeln.")
    return core.last_price(prices, sym)


def cmd_status(a):
    acc, pos, prices = core.load("account", {}), core.load("positions", []), core.load("prices", {})
    rules, trades, lessons = core.load("rules", {}), core.load("trades", []), core.load("lessons", {"items": []})
    print("KONTO:", json.dumps(acc, ensure_ascii=False))
    print("US-Börse:", core.us_session(), "| Zürich:", core.zh_now().strftime("%a %d.%m. %H:%M"))
    print("KURSE (Stand", prices.get("updatedAt"), ") USD/CHF", prices.get("fx", {}).get("USDCHF"))
    for s, m in prices.get("markets", {}).items():
        print(f"  {s}: {m.get('price')}  ({m.get('source')}, {len(m.get('candles', []))} 5-Min-Kerzen in data/prices.json)")
    if prices.get("errors"):
        print("  Fehler:", prices["errors"])
    print("OFFENE POSITIONEN:", json.dumps(pos, ensure_ascii=False, indent=1))
    print("REGELN v", rules.get("version"), ":", json.dumps(rules.get("strategies"), ensure_ascii=False))
    print("LETZTE 20 TRADES:")
    for t in trades[-20:]:
        print(f"  {t['id']} {t['symbol']} {t['side']} {t['strategy']} pnl {t['pnl']:+.2f} | {t['exitReason']} | Lektion: {t.get('lesson') or 'FEHLT'}")
    print("LEKTIONEN:")
    for l in lessons["items"][-40:]:
        print(f"  {l['date']}: {l['text']}")


def cmd_open(a):
    acc, pos, prices, rules = core.load("account", None), core.load("positions", []), core.load("prices", {}), core.load("rules", {})
    sym, side = a.symbol.upper(), a.side.capitalize()
    if sym not in core.SYMBOLS: sys.exit(f"Unbekannter Markt {sym}.")
    if side not in ("Long", "Short"): sys.exit("side muss Long oder Short sein.")
    if len(pos) >= core.MAX_POS: sys.exit("Schon 3 offene Positionen.")
    if any(p["symbol"] == sym for p in pos): sys.exit(f"{sym} ist schon offen.")
    if sym in core.STOCKS and core.us_session() != "open": sys.exit("US-Börse nicht offen (oder schon nach 15:50 NY).")
    if core.us_session() == "closing": sys.exit("Nach 15:50 NY keine neuen Trades.")
    strat = next((s for s in rules.get("strategies", []) if s["name"] == a.strategy), None)
    if not strat or strat.get("active") is False: sys.exit(f"Strategie '{a.strategy}' unbekannt oder pausiert.")
    entry, fx = latest(prices, sym), core.fx_now(prices)
    if side == "Long" and not (a.stop < entry < a.target): sys.exit(f"Long braucht Stop < Kurs {entry} < Ziel.")
    if side == "Short" and not (a.target < entry < a.stop): sys.exit(f"Short braucht Ziel < Kurs {entry} < Stop.")
    eq = core.equity(acc, pos, prices)
    risk_chf = min(0.01 * eq * (float(strat["weight"]) / 0.25), core.MAX_RISK * eq)
    qty = risk_chf / (abs(entry - a.stop) * fx)
    qty = min(qty, core.MAX_POS_SHARE * eq / (entry * fx))
    qty = round(qty, 6)
    notional_chf = qty * entry * fx
    fee = core.fee_chf(sym, qty * entry, fx)
    if notional_chf + fee > acc["cash"]: sys.exit("Zu wenig Bargeld.")
    if fee > 0.5 * risk_chf: print(f"WARNUNG: Gebühr {fee:.2f} CHF ist mehr als die Hälfte des Risikos {risk_chf:.2f} CHF.")
    pid = "t-" + dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M%S") + "-" + sym
    p = {"id": pid, "symbol": sym, "side": side, "strategy": a.strategy, "qty": qty, "entry": entry,
         "stop": a.stop, "target": a.target, "sizeChf": core.r2(notional_chf), "entryFee": core.r2(fee),
         "fxUsdChf": fx, "entryTime": core.now_iso(), "reason": a.reason, "riskChf": core.r2(risk_chf)}
    if side == "Short":
        p["marginChf"] = core.r2(notional_chf)
    acc["cash"] = core.r2(acc["cash"] - notional_chf - fee)
    pos.append(p)
    acc["equity"] = core.equity(acc, pos, prices); acc["updatedAt"] = core.now_iso()
    core.save("positions", pos); core.save("account", acc)
    print("ERÖFFNET:", json.dumps(p, ensure_ascii=False))


def cmd_close(a):
    acc, pos, prices, trades = core.load("account", None), core.load("positions", []), core.load("prices", {}), core.load("trades", [])
    p = next((x for x in pos if x["id"] == a.id), None)
    if not p: sys.exit("Position nicht gefunden.")
    delta, t = core.close_position(p, latest(prices, p["symbol"]), a.reason, prices, a.lesson or "")
    acc["cash"] = core.r2(acc["cash"] + delta)
    pos = [x for x in pos if x["id"] != a.id]
    trades.append(t)
    acc["equity"] = core.equity(acc, pos, prices); acc["updatedAt"] = core.now_iso()
    core.save("positions", pos); core.save("trades", trades); core.save("account", acc)
    print("GESCHLOSSEN:", json.dumps(t, ensure_ascii=False))


def cmd_lesson(a):
    trades = core.load("trades", [])
    t = next((x for x in trades if x["id"] == a.id), None)
    if not t: sys.exit("Trade nicht gefunden.")
    t["lesson"] = a.text
    core.save("trades", trades); print("OK")


def cmd_learn(a):
    l = core.load("lessons", {"items": []})
    l["items"].append({"date": core.zh_now().strftime("%d.%m.%Y"), "text": a.text})
    l["items"] = l["items"][-40:]
    core.save("lessons", l); print("OK")


def cmd_log(a):
    runs = core.load("runs", [])
    runs.append({"time": core.now_iso(), "title": a.title, "summary": a.summary})
    core.save("runs", runs[-300:])
    acc, pos, prices = core.load("account", None), core.load("positions", []), core.load("prices", {})
    acc["equity"] = core.equity(acc, pos, prices); acc["updatedAt"] = core.now_iso(); core.save("account", acc)
    eq = core.load("equity", []); eq.append({"t": core.now_iso(), "equity": acc["equity"]}); core.save("equity", eq[-3000:])
    print("OK, Kontowert", acc["equity"])


def cmd_stats(a):
    trades = core.load("trades", [])
    if a.days:
        cut = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=a.days)
        trades = [t for t in trades if dt.datetime.fromisoformat(t["exitTime"].replace("Z", "+00:00")) >= cut]
    by = {}
    for t in trades:
        by.setdefault(t["strategy"], []).append(t)
    by["GESAMT"] = trades
    for k, ts in by.items():
        if not ts: print(k, ": keine Trades"); continue
        w = [t["pnl"] for t in ts if t["pnl"] > 0]; l = [t["pnl"] for t in ts if t["pnl"] <= 0]
        pf = sum(w) / abs(sum(l)) if l and sum(l) != 0 else float("inf")
        fees = sum(t["fees"] for t in ts); gross = sum(t["pnl"] + t["fees"] for t in ts)
        print(f"{k}: {len(ts)} Trades, Treffer {len(w)/len(ts)*100:.0f} %, Netto {sum(t['pnl'] for t in ts):+.2f} CHF, "
              f"Ø Gewinn {sum(w)/len(w) if w else 0:.2f}, Ø Verlust {sum(l)/len(l) if l else 0:.2f}, Profit-Faktor {pf:.2f}, "
              f"Gebühren {fees:.2f} CHF, Brutto {gross:+.2f} CHF")
    eq = [e["equity"] for e in core.load("equity", [])]
    peak, dd = 0, 0
    for v in eq:
        peak = max(peak, v); dd = max(dd, (peak - v) / peak * 100 if peak else 0)
    print(f"Max. Drawdown seit Start: {dd:.1f} %")


def cmd_rules(a):
    new = json.load(open(a.file, encoding="utf-8"))
    old = core.load("rules", {})
    act = [s for s in new["strategies"] if s.get("active") is not False]
    tot = sum(float(s["weight"]) for s in act)
    if abs(tot - 1) > 0.01: sys.exit(f"Gewichte der aktiven Strategien ergeben {tot}, nicht 1.0.")
    for s in act:
        if not 0.1 <= float(s["weight"]) <= 0.4: sys.exit(f"Gewicht {s['name']} ausserhalb 0.1–0.4.")
        o = next((x for x in old.get("strategies", []) if x["name"] == s["name"]), None)
        if o and abs(float(s["weight"]) - float(o["weight"])) > 0.1001: sys.exit(f"{s['name']}: max. ±0.1 pro Woche.")
    new["version"] = int(old.get("version", 0)) + 1
    new["updatedAt"] = core.now_iso()
    new.setdefault("risk", old.get("risk")); new.setdefault("fees", old.get("fees"))
    if not new.get("changelog", "").startswith(old.get("changelog", "")[:20]):
        sys.exit("changelog muss den alten Verlauf behalten und eine neue Zeile ergänzen.")
    core.save("rules", new); print("Regeln v", new["version"], "gespeichert")


def cmd_report(a):
    reps = core.load("reports", [])
    reps = [r for r in reps if r["week"] != a.week]
    reps.append({"week": a.week, "pnl": a.pnl, "text": open(a.file, encoding="utf-8").read(), "time": core.now_iso()})
    core.save("reports", reps); print("OK")


ap = argparse.ArgumentParser()
sp = ap.add_subparsers(dest="cmd", required=True)
sp.add_parser("status")
o = sp.add_parser("open"); o.add_argument("--symbol", required=True); o.add_argument("--side", required=True)
o.add_argument("--strategy", required=True); o.add_argument("--stop", type=float, required=True)
o.add_argument("--target", type=float, required=True); o.add_argument("--reason", required=True)
c = sp.add_parser("close"); c.add_argument("--id", required=True); c.add_argument("--reason", required=True); c.add_argument("--lesson")
l = sp.add_parser("lesson"); l.add_argument("--id", required=True); l.add_argument("--text", required=True)
n = sp.add_parser("learn"); n.add_argument("--text", required=True)
g = sp.add_parser("log"); g.add_argument("--title", required=True); g.add_argument("--summary", required=True)
s = sp.add_parser("stats"); s.add_argument("--days", type=int)
r = sp.add_parser("rules"); r.add_argument("--file", required=True)
p = sp.add_parser("report"); p.add_argument("--week", required=True); p.add_argument("--pnl", type=float, required=True); p.add_argument("--file", required=True)
a = ap.parse_args()
globals()["cmd_" + a.cmd](a)
