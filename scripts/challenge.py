"""Tages-Challenge (Spielgeld): Jede Strategie aus dem Labor macht pro Börsentag genau EINEN Trade
(ihr erstes Signal des Tages, Position bis 1'000 CHF, Risiko 10 CHF, Gebühren wie im Hauptkonto).
Nach jedem Trade eine automatische Reflexion (was ist passiert, was lernen wir), dazu laufende Erkenntnisse.
Gezählt wird kumuliert seit dem Start am 03.12.2026.
- today(prices): im 15-Min-Lauf, heutiger Stand (Trades evtl. noch offen)
- finalize(data): täglich nach Börsenschluss im Labor-Lauf, abgeschlossene Tage festschreiben
"""
import os, sys, datetime as dt
sys.path.insert(0, os.path.dirname(__file__))
import core, lab

START = "2026-12-03"
NOTIONAL = 1000.0
REAL = [s for s in lab.STRAT_IDS if not s.startswith("B")]
NAMES = {s[0]: s[1] for s in lab.STRATS}


PARAMS = None


def params_for(sid, date):
    """Regeln je Strategie: Verlauf in data/challenge/params.json; es gilt der letzte Eintrag mit from <= Datum."""
    global PARAMS
    if PARAMS is None:
        PARAMS = core.load("challenge/params", {}) or {}
    base = {"active": True, "markets": None, "opt": {"cap": NOTIONAL}, "v": 1}
    if sid.startswith("B"):
        return base
    hist = (PARAMS.get("strategies", {}).get(sid) or {}).get("history") or []
    cur = [h for h in hist if h["from"] <= date]
    if not cur:
        return base
    v = cur[-1]["v"]
    import challenge_opt
    return {"active": True, "markets": challenge_opt.MK[v["marketsLabel"]],
            "opt": {"cap": NOTIONAL, "r": v["r"], "t": v["t"], "ff": v["ff"], "trend": v["trend"]}, "v": len(cur) + 1}


def first_trade(sid, sym, date, bars, ctx, fx):
    pr = params_for(sid, date)
    if not pr["active"] or (pr["markets"] and sym not in pr["markets"]):
        return None
    tr = lab.run_day(sid, sym, date, bars, ctx, fx, opt=pr["opt"])
    if tr:
        tr[0]["v"] = pr["v"]
    return tr[0] if tr else None


def reflect(t, bars, R):
    """Automatische Reflexion aus dem Kursverlauf während des Trades."""
    side = 1 if t["side"] == "Long" else -1
    i0 = next((i for i, b in enumerate(bars) if b[0] >= t["t0"]), 0)
    i1 = next((i for i, b in enumerate(bars) if b[0] >= t["t1"]), len(bars) - 1)
    seg = bars[i0:i1 + 1] or bars[i0:i0 + 1]
    best = max((b[2] - t["in"]) * side if side > 0 else (t["in"] - b[3]) for b in seg)
    worst = min((b[3] - t["in"]) * side if side > 0 else (t["in"] - b[2]) for b in seg)
    mfe, mae = round(best / R, 2) if R else 0, round(worst / R, 2) if R else 0
    mins = int((t["t1"] - t["t0"]) / 60)
    why = t["why"]
    if why == "Ziel":
        txt = f"Ziel nach {mins} Min. erreicht – das Signal hat funktioniert."
        lesson = "Signal bestätigt; gleiche Regeln beibehalten."
    elif why == "Stop" and mfe >= 1:
        txt = f"Lief zuerst {mfe:+.1f}R ins Plus, drehte dann bis zum Stop."
        lesson = "Gewinn teilweise mitnehmen oder Stop nach +1R auf Einstieg nachziehen."
    elif why == "Stop" and mfe < 0.3:
        txt = f"Ging fast sofort gegen uns (bestes Zwischenergebnis {mfe:+.1f}R) – Fehlsignal nach {mins} Min."
        lesson = "Einstieg war zu früh oder gegen den Markt; Filter (z. B. Trendrichtung) prüfen."
    elif why == "Stop":
        txt = f"Stop nach {mins} Min., zwischendurch {mfe:+.1f}R im Plus."
        lesson = "Normaler Verlust im Rahmen des Risikos."
    elif why == "Schluss":
        txt = f"Bis Börsenschluss gehalten ({mins} Min.), bestes Zwischenergebnis {mfe:+.1f}R, schlechtestes {mae:+.1f}R."
        lesson = "Weder Stop noch Ziel – das Ziel war evtl. zu weit weg." if mfe < 1.5 else "Ziel knapp verpasst – evtl. näheres Ziel testen."
    elif why == "Signal":
        txt = f"Ausstieg durch Gegensignal nach {mins} Min. (bestes {mfe:+.1f}R)."
        lesson = "Signal-Ausstieg hat das Risiko begrenzt." if t["pnl"] < 0 else "Signal-Ausstieg hat den Gewinn gesichert."
    else:
        txt = f"Noch offen seit {mins} Min. (bisher bestes {mfe:+.1f}R, schlechtestes {mae:+.1f}R)."
        lesson = ""
    if t["fees"] > abs(t["gross"]) and why != "offen":
        txt += f" Die Gebühren ({t['fees']:.2f} CHF) waren grösser als die Kursbewegung ({t['gross']:+.2f} CHF)."
    return {"mfe": mfe, "mae": mae, "mins": mins, "text": txt, "lesson": lesson}


def make(sid, sym, date, bars, ctx, fx):
    t = first_trade(sid, sym, date, bars, ctx, fx)
    if not t:
        return None
    t["name"] = NAMES[sid]
    t["refl"] = reflect(t, bars, lab.Day(sym, date, bars, ctx).R)
    return t


def pick_daily(cands):
    """Pro Strategie EIN Trade pro Tag: der früheste Einstieg über alle Märkte."""
    out = {}
    for t in cands:
        k = t["s"]
        if k not in out or t["t0"] < out[k]["t0"]:
            out[k] = t
    return out


def insights(trades):
    """Laufende Erkenntnisse pro Strategie aus allen abgeschlossenen Challenge-Trades."""
    res = {}
    for sid in lab.STRAT_IDS:
        ts = [t for t in trades if t["s"] == sid]
        if not ts:
            continue
        n = len(ts); w = [t for t in ts if t["pnl"] > 0]; lo = [t for t in ts if t["pnl"] <= 0]
        cum = round(sum(t["pnl"] for t in ts), 2)
        notes = []
        if n >= 3:
            gave_back = [t for t in lo if t["refl"]["mfe"] >= 1]
            if lo and len(gave_back) / len(lo) >= 0.4:
                notes.append(f"{len(gave_back)} von {len(lo)} Verlusten waren vorher mind. +1R im Plus → Stop nachziehen testen.")
            fast = [t for t in lo if t["refl"]["mfe"] < 0.3]
            if lo and len(fast) / len(lo) >= 0.5:
                notes.append(f"{len(fast)} von {len(lo)} Verlusten gingen sofort gegen uns → Einstiegsfilter fehlt.")
            fee_dom = [t for t in ts if t["fees"] > abs(t["gross"])]
            if len(fee_dom) / n >= 0.5:
                notes.append(f"Bei {len(fee_dom)} von {n} Trades waren die Gebühren grösser als die Bewegung.")
            mk = {}
            for t in ts:
                mk[t["m"]] = mk.get(t["m"], 0) + t["pnl"]
            best = max(mk, key=mk.get); worst = min(mk, key=mk.get)
            if mk[best] > 0:
                notes.append(f"Bester Markt bisher: {best} ({mk[best]:+.2f} CHF), schwächster: {worst} ({mk[worst]:+.2f} CHF).")
        else:
            notes.append("Noch zu wenig Trades für Schlüsse (mind. 3).")
        res[sid] = {"n": n, "win": round(len(w) / n * 100), "cum": cum, "notes": notes}
    return res


def finalize(data, fx):
    """data: {sym: {date: bars}} voller Tage. Schreibt abgeschlossene Tage ab START fest."""
    trades = core.load("challenge/trades", [])
    done = {t["d"] for t in trades}
    dates = sorted({d for days in data.values() for d in days if d >= START and d not in done})
    for d in dates:
        cands = []
        for sym, days in data.items():
            if d not in days:
                continue
            ctx = lab.day_context(sym, days, d)
            if not ctx:
                continue
            for sid in lab.STRAT_IDS:
                t = make(sid, sym, d, days[d], ctx, fx)
                if t and not t.get("open"):
                    cands.append(t)
        trades += list(pick_daily(cands).values())
    trades.sort(key=lambda t: (t["d"], t["s"]))
    core.save("challenge/trades", trades)
    write_summary(trades, core.load("challenge/today", {}))
    return trades


def today(prices):
    ctxs = core.load("lab/context", None)
    if not ctxs:
        return
    fx = prices.get("fx", {}).get("USDCHF") or 0.85
    final = core.load("challenge/trades", [])
    cands, date = [], None
    for sym, ctx in ctxs.items():
        m = prices.get("markets", {}).get(sym)
        if not m or not ctx:
            continue
        days = lab.split_days(m.get("candles", []), partial=True)
        if not days:
            continue
        d = max(days)
        if d < START or d == ctx.get("lastDate") or any(t["d"] == d for t in final):
            continue
        date = d
        for sid in lab.STRAT_IDS:
            t = make(sid, sym, d, days[d], ctx, fx)
            if t:
                cands.append(t)
    td = {"date": date, "updatedAt": core.now_iso(), "trades": list(pick_daily(cands).values())}
    core.save("challenge/today", td)
    write_summary(final, td)


def write_summary(final, td):
    live = (td or {}).get("trades", [])
    allt = final + live
    per = {}
    for sid in lab.STRAT_IDS:
        f = [t for t in final if t["s"] == sid]; l = [t for t in live if t["s"] == sid]
        pp = params_for(sid, "9999-12-31")
        per[sid] = {"paused": not pp["active"], "name": NAMES[sid], "cum": round(sum(t["pnl"] for t in f + l), 2), "closed": round(sum(t["pnl"] for t in f), 2),
                    "today": round(sum(t["pnl"] for t in l), 2) if l else None, "n": len(f) + len(l), "base": sid.startswith("B")}
    days = sorted({t["d"] for t in allt})
    curve, run = [], 0.0
    for d in days:
        run += sum(t["pnl"] for t in allt if t["d"] == d and not t["s"].startswith("B"))
        curve.append([d, round(run, 2)])
    real = [t for t in allt if not t["s"].startswith("B")]
    summ = {"start": START, "updatedAt": core.now_iso(), "total": round(sum(t["pnl"] for t in real), 2),
            "trades": len(real), "wins": sum(1 for t in real if t["pnl"] > 0), "days": len(days), "curve": curve,
            "per": per, "insights": insights([t for t in final])}
    core.save("challenge/summary", summ)
