#!/usr/bin/env python3
"""Trägt den Stand der Trading-Unteragenten in data/team.json ein (die Thronn-App zeigt ihn an).

Beispiel:
  python scripts/team.py --id markt --status ok --text "Trend aufwärts, nur Breakout-Strategien frei"
  python scripts/team.py ziel   # zeigt Trefferquote und Profit-Faktor gegen das Ziel (75 % / 1,3)
Status: ok | warnung | fehler | neu
IDs: markt, news, kritiker, risiko, exit (täglich 15:40) · overfit, verlust, erfinder (Sa Wochenbericht)
"""
import argparse, json, os, sys
from datetime import datetime
try:
    from zoneinfo import ZoneInfo
    TZ = ZoneInfo("Europe/Zurich")
except Exception:
    TZ = None

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
P = os.path.join(ROOT, "data", "team.json")
IDS = ["markt", "news", "kritiker", "risiko", "exit", "overfit", "verlust", "erfinder"]
ZIEL = {"trefferquote": 75, "profitfaktor": 1.3, "min_trades": 20}


def ziel():
    t = json.load(open(os.path.join(ROOT, "data", "trades.json"), encoding="utf-8"))
    t = t if isinstance(t, list) else t.get("trades", [])
    pnl = [float(x.get("pnl", 0) or 0) for x in t]  # trades.json = geschlossene Trades, pnl nach Gebühren
    n = len(pnl)
    if not n:
        return {"trades": 0, "trefferquote": None, "profitfaktor": None, "erreicht": False}
    g = sum(p for p in pnl if p > 0); v = -sum(p for p in pnl if p < 0)
    wq = round(100 * sum(1 for p in pnl if p > 0) / n, 1)
    pf = round(g / v, 2) if v > 0 else None
    ok = n >= ZIEL["min_trades"] and wq >= ZIEL["trefferquote"] and (pf is None or pf > ZIEL["profitfaktor"])
    return {"trades": n, "trefferquote": wq, "profitfaktor": pf, "erreicht": ok}


a = argparse.ArgumentParser()
a.add_argument("cmd", nargs="?", default="set")
a.add_argument("--id", choices=IDS)
a.add_argument("--status", choices=["ok", "warnung", "fehler", "neu"])
a.add_argument("--text")
o = a.parse_args()

d = json.load(open(P, encoding="utf-8")) if os.path.exists(P) else {"agenten": {}}
now = (datetime.now(TZ) if TZ else datetime.now()).strftime("%d.%m.%Y %H:%M")
d["ziel"] = dict(ZIEL, **ziel())
if o.cmd == "ziel":
    print(json.dumps(d["ziel"], ensure_ascii=False))
    sys.exit(0)
if not o.id:
    sys.exit("--id fehlt")
e = d["agenten"].setdefault(o.id, {})
if o.status: e["status"] = o.status
if o.text: e["text"] = o.text.strip()
e["letzter"] = now
d["stand"] = now
json.dump(d, open(P, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("OK", o.id, e.get("status"), now)
