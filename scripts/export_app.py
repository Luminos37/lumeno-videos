"""Erzeugt die Dokumente für die claude.ai-App (Artifact-Datenbank).

Schreibt nach /tmp/app/<doc>.json. Claude schreibt diese danach mit db_write (op "set")
in die Pfade journal/state, journal/trades, journal/runs, journal/equity, journal/reports.
"""
import json, os
import core

OUT = "/tmp/app"
os.makedirs(OUT, exist_ok=True)

prices = core.load("prices", {})
slim = {"updatedAt": prices.get("updatedAt"), "session": prices.get("session"), "fx": prices.get("fx", {}), "markets": {}}
for s, m in prices.get("markets", {}).items():
    c = m.get("candles", [])
    last_day = c[-1][0] // 86400 if c else 0
    day = [[x[0], round(x[4], 2)] for x in c if x[0] // 86400 == last_day]
    today = day[::max(1, len(day) // 30)]  # max. ca. 30 Punkte
    slim["markets"][s] = {"price": m.get("price"), "source": m.get("source"), "open": (c and [x for x in c if x[0] // 86400 == last_day][0][1]) or None, "spark": today}

docs = {
    "state": {"account": core.load("account", {}), "positions": core.load("positions", []),
              "rules": core.load("rules", {}), "lessons": core.load("lessons", {"items": []})["items"][-40:], "prices": slim},
    "trades": {"items": core.load("trades", [])[-400:]},
    "runs": {"items": core.load("runs", [])[-60:]},
    "equity": {"items": [[e["t"], e["equity"]] for e in core.load("equity", [])][-1500:]},
    "reports": {"items": core.load("reports", [])[-26:]},
    "lab": {"results": core.load("lab/results", None), "today": core.load("lab/today", None)},
}
if docs["lab"]["results"]:
    for x in docs["lab"]["results"]["strategies"]:
        c = x["backtest"].get("curve") or []
        c = [[d, round(v)] for d, v in c]
        x["backtest"]["curve"] = c[::2] + ([c[-1]] if len(c) % 2 == 0 and c else [])
        for k in ("backtest", "beforeFees"):
            x.get(k, {}).pop("pAdj", None)
for k, v in docs.items():
    s = json.dumps(v, ensure_ascii=False, separators=(",", ":"))
    if len(s.encode()) > 240_000:
        raise SystemExit(f"{k} ist zu gross ({len(s)} Bytes) – Liste kürzen.")
    open(f"{OUT}/{k}.json", "w", encoding="utf-8").write(s)
    print(f"journal/{k}: {len(s)} Bytes -> {OUT}/{k}.json")
