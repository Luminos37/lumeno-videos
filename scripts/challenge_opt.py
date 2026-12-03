"""Laufende Verbesserung der Tages-Challenge – alle 12 Strategien bleiben aktiv.
Jeden Abend nach Börsenschluss (trading-lab.yml):
1. Für jede Strategie 192 Varianten (Märkte, Stop, Ziel, Gebühren-Filter, Trendfilter) auf den letzten 40 Börsentagen
   nach Challenge-Regeln (1 Trade pro Tag) durchrechnen – nur Vergangenheit, kein Blick in die Zukunft.
2. Die beste Variante gilt ab dem nächsten Börsentag. Gewechselt wird nur, wenn sie klar besser ist (mind. 3 CHF),
   damit die Regeln nicht wegen Zufall hin und her springen.
3. Jede Änderung wird mit Grund protokolliert (was lief falsch, was ändert sich).
4. 1'000 simulierte Trades (Bootstrap) je Strategie zeigen, was die aktuelle Variante erwarten lässt.
"""
import os, sys, json, random, itertools, statistics as st, datetime as dt
sys.path.insert(0, os.path.dirname(__file__))
import lab, core

WINDOW = 40
HYST = 3.0
MK = {"alle": ["AAPL", "TSLA", "SPY", "BTC", "ETH"], "krypto": ["BTC", "ETH"], "aktien": ["AAPL", "TSLA", "SPY"],
      "AAPL": ["AAPL"], "TSLA": ["TSLA"], "SPY": ["SPY"], "BTC": ["BTC"], "ETH": ["ETH"]}
GRID = [dict(r=r, t=t, ff=ff, trend=tr) for r, t, ff, tr in itertools.product([1.0, 2.0, 3.0], [1.0, 1.5], [None, 0.3], [False, True])]
BASE = {"marketsLabel": "alle", "r": 1.0, "t": 1.0, "ff": None, "trend": False}


def key(v):
    return (v["marketsLabel"], v["r"], v["t"], v["ff"], v["trend"])


def describe(v):
    return (f"Märkte {v['marketsLabel']}, Stop {v['r']:g}×, Ziel {v['t']:g}×, Gebühren-Filter {'an' if v['ff'] else 'aus'}, "
            f"Trendfilter {'an' if v['trend'] else 'aus'}")


def what_went_wrong(trades):
    lo = [t for t in trades if t["pnl"] <= 0]
    if not lo:
        return "Keine Verluste im Fenster."
    parts = []
    fast = sum(1 for t in lo if t.get("refl", {}).get("mfe", 0) < 0.3)
    back = sum(1 for t in lo if t.get("refl", {}).get("mfe", 0) >= 1)
    fee = sum(1 for t in trades if t["fees"] > abs(t["gross"]))
    if fast: parts.append(f"{fast} von {len(lo)} Verlusten gingen sofort gegen uns")
    if back: parts.append(f"{back} lagen vorher mind. +1R im Plus")
    if fee: parts.append(f"bei {fee} Trades waren die Gebühren grösser als die Bewegung")
    return "; ".join(parts) + "." if parts else f"{len(lo)} Verluste ohne klares Muster."


def next_day(d):
    x = dt.date.fromisoformat(d) + dt.timedelta(days=1)
    while x.weekday() >= 5:
        x += dt.timedelta(days=1)
    return x.isoformat()


def reoptimize(days, fx, asof):
    """days: {sym: {date: bars}} nur abgeschlossene Tage. asof: letzter Tag mit Daten."""
    import challenge
    P = core.load("challenge/params", {}) or {}
    P.setdefault("strategies", {})
    alld = sorted({d for v in days.values() for d in v})
    win = alld[-WINDOW:]
    ctx = {s: {d: lab.day_context(s, days[s], d) for d in days[s] if d in win} for s in days}
    eff = next_day(max(asof, dt.datetime.now(lab.NY).date().isoformat()))  # nie rückwirkend
    for sid in [s for s in lab.STRAT_IDS if not s.startswith("B")]:
        firsts = {}
        for gi, g in enumerate(GRID):
            opt = dict(g, cap=challenge.NOTIONAL)
            for s in days:
                for d in win:
                    if d not in days[s] or not ctx[s].get(d):
                        continue
                    tr = lab.run_day(sid, s, d, days[s][d], ctx[s][d], fx, opt=opt)
                    if tr and not tr[0].get("open"):
                        firsts[(gi, s, d)] = tr[0]
        res = {}
        for gi, g in enumerate(GRID):
            for mk, syms in MK.items():
                pd_ = {}
                for (gj, s, d), t in firsts.items():
                    if gj == gi and s in syms and (d not in pd_ or t["t0"] < pd_[d]["t0"]):
                        pd_[d] = t
                tr = list(pd_.values())
                v = dict(g, marketsLabel=mk)
                res[key(v)] = (sum(t["pnl"] for t in tr), tr, v)
        cands = [r for r in res.values() if len(r[1]) >= 8] or list(res.values())
        best = max(cands, key=lambda r: r[0])
        S = P["strategies"].get(sid) or {}
        hist = S.get("history") or []
        cur = hist[-1]["v"] if hist else BASE
        cur_r = res.get(key(cur), (float("-inf"), [], cur))
        name = dict((x[0], x[1]) for x in lab.STRATS)[sid]
        for tr_list, v in ((cur_r[1], cur), (best[1], best[2])):
            for t in tr_list:
                if "refl" not in t:
                    bars = days[t["m"]][t["d"]]
                    t["refl"] = challenge.reflect(t, bars, lab.Day(t["m"], t["d"], bars, ctx[t["m"]][t["d"]], v["r"]).R)
        if not hist or (best[0] > cur_r[0] + HYST and key(best[2]) != key(cur)):
            ch_tr = [t for t in core.load("challenge/trades", []) if t["s"] == sid]
            reason = (f"Letzte {len(win)} Börsentage: alte Regeln {cur_r[0]:+.2f} CHF, neue {best[0]:+.2f} CHF. "
                      f"Was falsch lief: {what_went_wrong(cur_r[1])}"
                      + (f" In der Challenge bisher: {what_went_wrong(ch_tr)}" if ch_tr else ""))
            hist.append({"from": eff, "v": best[2], "reason": reason, "asof": asof})
            used = best
        else:
            used = cur_r
        pn = [t["pnl"] for t in used[1]] or [0.0]
        rng = random.Random(sid + asof)
        sims = [rng.choice(pn) for _ in range(1000)]
        blocks = [sum(rng.choice(pn) for _ in range(20)) for _ in range(1000)]
        P["strategies"][sid] = {"name": name, "active": True, "history": hist[-30:],
                                "window": {"days": len(win), "pnl": round(used[0], 2), "n": len(used[1])},
                                "sim": {"trades": 1000, "avg": round(st.mean(sims), 3), "win": round(sum(x > 0 for x in sims) / 10, 1),
                                        "p20": round(sum(x > 0 for x in blocks) / 10, 1),
                                        "q05": round(sorted(blocks)[50], 2), "q95": round(sorted(blocks)[949], 2)}}
        print(sid, describe(hist[-1]["v"]), "ab", hist[-1]["from"], "Fenster", round(used[0], 2))
    P.update({"updatedAt": core.now_iso(), "asof": asof, "window": WINDOW, "mode": "laufend"})
    core.save("challenge/params", P)
    return P
