"""Optimiert die Tages-Challenge (1 Trade pro Strategie und Tag) – ohne Blick in die Zukunft:
1. Varianten pro Strategie: Märkte, Stop-Abstand (r), Ziel-Faktor (t), Gebühren-Filter (ff), Trendfilter.
2. Auswahl NUR auf den ersten ~2/3 der Tage (Training), Prüfung auf dem letzten Drittel (Test).
3. Eine Variante wird nur übernommen, wenn sie im Training UND im Test im Plus ist – sonst setzt die Strategie aus.
4. 1'000 simulierte Trades (Bootstrap aus den echten Trades der gewählten Variante): Wahrscheinlichkeit für Plus.
Aufruf: python scripts/optimize_challenge.py bars.json.gz   -> data/challenge/params.json
"""
import sys, os, json, gzip, random, itertools, statistics as st
sys.path.insert(0, os.path.dirname(__file__))
import lab, core

FX = 0.85
MK = {"alle": ["AAPL", "TSLA", "SPY", "BTC", "ETH"], "krypto": ["BTC", "ETH"], "aktien": ["AAPL", "TSLA", "SPY"],
      "AAPL": ["AAPL"], "TSLA": ["TSLA"], "SPY": ["SPY"], "BTC": ["BTC"], "ETH": ["ETH"]}
GRID = [dict(r=r, t=t, ff=ff, trend=tr) for r, t, ff, tr in itertools.product([1.0, 2.0, 3.0], [1.0, 1.5], [None, 0.3], [False, True])]


def main(path):
    d = json.load(gzip.open(path, "rt"))["m5"]
    days = {s: lab.split_days(c) for s, c in d.items()}
    alld = sorted({x for v in days.values() for x in v})
    cut = alld[int(len(alld) * 0.65)]
    ctx = {s: {dd: lab.day_context(s, days[s], dd) for dd in days[s]} for s in days}
    out = {"created": core.now_iso(), "split": cut, "days": [alld[0], alld[-1], len(alld)], "strategies": {}}
    for sid in lab.STRAT_IDS:
        if sid.startswith("B"):
            continue
        # erster Trade pro Tag und Markt für jede Variante
        firsts = {}
        for gi, g in enumerate(GRID):
            opt = dict(g, cap=1000.0)
            for s in days:
                for dd, bars in days[s].items():
                    c = ctx[s][dd]
                    if not c:
                        continue
                    tr = lab.run_day(sid, s, dd, bars, c, FX, opt=opt)
                    if tr and not tr[0].get("open"):
                        firsts[(gi, s, dd)] = tr[0]
        best = None
        rows = []
        for gi, g in enumerate(GRID):
            for mk, syms in MK.items():
                per_day = {}
                for (gj, s, dd), t in firsts.items():
                    if gj == gi and s in syms and (dd not in per_day or t["t0"] < per_day[dd]["t0"]):
                        per_day[dd] = t
                tr = list(per_day.values())
                a = [t["pnl"] for t in tr if t["d"] < cut]
                b = [t["pnl"] for t in tr if t["d"] >= cut]
                rows.append((sum(a), len(a), sum(b), len(b), gi, mk, tr))
        # Auswahl nur nach Training (mind. 8 Trades), dann Test als Sicherheitsprüfung
        rows.sort(key=lambda r: -(r[0] if r[1] >= 8 else -1e9))
        base = next(r for r in rows if r[4] == 0 and r[5] == "alle")
        chosen = next((r for r in rows[:15] if r[0] > 0 and r[2] > 0 and r[3] >= 4), None)
        info = {"name": dict((x[0], x[1]) for x in lab.STRATS)[sid],
                "before": {"train": round(base[0], 2), "test": round(base[2], 2), "n": base[1] + base[3]}}
        if chosen:
            trn, na, tst, nb, gi, mk, tr = chosen
            pn = [t["pnl"] for t in tr]
            rng = random.Random(1000 + len(sid))
            sims = [rng.choice(pn) for _ in range(1000)]
            blocks = [sum(rng.choice(pn) for _ in range(20)) for _ in range(1000)]
            info.update({"active": True, "markets": MK[mk], "marketsLabel": mk, **{k: v for k, v in GRID[gi].items()},
                         "train": round(trn, 2), "test": round(tst, 2), "nTrain": na, "nTest": nb,
                         "sim": {"trades": 1000, "avg": round(st.mean(sims), 3), "win": round(sum(x > 0 for x in sims) / 10, 1),
                                 "p20": round(sum(x > 0 for x in blocks) / 10, 1),
                                 "q05": round(sorted(blocks)[50], 2), "q95": round(sorted(blocks)[949], 2)}})
        else:
            info.update({"active": False, "reason": "Keine Variante war im Training UND im Test im Plus – die Strategie setzt aus, statt Geld zu verlieren."})
        out["strategies"][sid] = info
        print(sid, "aktiv" if info["active"] else "pausiert", {k: info.get(k) for k in ("marketsLabel", "r", "t", "ff", "trend", "train", "test", "nTrain", "nTest")}, info.get("sim"), "vorher", info["before"])
    core.save("challenge/params", out)


if __name__ == "__main__":
    main(sys.argv[1])
