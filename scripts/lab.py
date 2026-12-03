"""Strategie-Labor: viele bekannte Daytrading-Strategien (aus Studien) und eigene Kombinationen
laufen nebeneinander mit Spielgeld. Gleiche Regeln für alle: 5-Min-Kerzen, US-Börsenzeit
9:30–16:00 New York (auch Krypto, damit es vergleichbar ist), Einstieg zum Eröffnungskurs der
nächsten Kerze (kein Blick in die Zukunft), Risiko 10 CHF pro Trade, max. 400 CHF pro Position,
Gebühren wie im Hauptkonto, alles vor Börsenschluss geschlossen.
"""
import math, random, statistics as st, datetime as dt
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
RISK_CHF = 10.0
MAX_NOTIONAL_CHF = 400.0
FEE_FILTER = None      # z. B. 0.25: Trade nur, wenn Gebühren < 25 % des Risikos
R_MULT = 1.0           # Skalierung des Stop-Abstands 1R
CRYPTO = {"BTC", "ETH"}
EXIT_SLOT = 77          # Kerze 15:55 -> Ausstieg zum Schlusskurs
LAST_ENTRY_SLOT = 74    # nach 15:40 keine neuen Einstiege (ausser Schluss-Momentum)

STRATS = [
    # id, Name, Typ, Quelle/Erklärung
    ("B0", "Zufall (Kontrollgruppe)", "Basis", "Um 10:00 zufällig Long oder Short, Stop 1R, Ziel 2R. Zeigt, wie viel reines Glück ausmacht – eine echte Strategie muss deutlich besser sein."),
    ("B1", "Kaufen und bis Schluss halten", "Basis", "Long zur Eröffnung, Verkauf vor Schluss. Vergleich mit dem Markt selbst."),
    ("S1", "ORB 5 Min (Zarattini & Aziz)", "Studie", "Richtung der ersten 5-Min-Kerze handeln, Stop am anderen Ende der Kerze, Ziel 10R oder Schluss. Quelle: Zarattini & Aziz 2023, «Can Day Trading Really Be Profitable?»"),
    ("S2", "ORB 15 Min Ausbruch", "Klassiker", "Ausbruch aus Hoch/Tief der ersten 15 Min. bis 12:00, Stop andere Seite, Ziel 2R. Klassische Opening-Range-Breakout-Regel (Toby Crabel)."),
    ("S3", "VWAP-Trend (Zarattini & Aziz)", "Studie", "Long über VWAP, Short darunter, beim Kreuzen drehen, max. 10 Trades/Tag. Quelle: Zarattini & Aziz 2023, «VWAP: The Holy Grail for Day Trading Systems»."),
    ("S4", "Noise-Area-Momentum (Zarattini, Aziz, Barbon)", "Studie", "Bänder aus der durchschnittlichen Bewegung seit Eröffnung der letzten 14 Tage; Kauf über dem oberen Band, Verkauf unter dem unteren, Prüfung nur um :00 und :30, Ausstieg unter max(Band, VWAP). Quelle: «Beat the Market» 2024."),
    ("S5", "Schluss-Momentum (Gao et al.)", "Studie", "Rendite von gestern Schluss bis 10:00 bestimmt die Richtung der letzten halben Stunde. Quelle: Gao, Han, Li & Zhou 2018, Journal of Financial Economics."),
    ("S6", "RSI(2) Mean Reversion (Connors)", "Klassiker", "RSI(2) unter 5 kaufen, über 95 verkaufen, Ausstieg wenn RSI(2) über/unter 50, Stop 1R. Nach Larry Connors, hier auf 5-Min-Kerzen."),
    ("S7", "Bollinger Mean Reversion", "Klassiker", "Schluss unter unterem Bollinger-Band (20, 2) kaufen, über oberem verkaufen, Ausstieg an der Mittellinie, Stop 1R."),
    ("S8", "Gap & Go", "Klassiker", "Gap über 0.5 % zu gestern und die ersten 15 Min. laufen in Gap-Richtung: mitgehen, Stop Tagestief/-hoch, Ziel 2R."),
    ("K1", "ORB 15 + VWAP + Tagesrichtung", "Neu (Kombi)", "Eigene Kombination: ORB-15-Ausbruch nur, wenn Kurs auf der richtigen Seite des VWAP liegt und der Tag seit gestern Schluss in dieselbe Richtung läuft."),
    ("K2", "Trend-Konsens 2 von 3", "Neu (Kombi)", "Eigene Kombination: um :00/:30 stimmen VWAP-Seite, ORB-15-Richtung und Noise-Band ab; Einstieg bei mind. 2 von 3 gleich, Ausstieg wenn die Mehrheit weg ist."),
    ("K3", "RSI(2) nur mit dem Trend", "Neu (Kombi)", "Eigene Kombination: RSI(2)-Rücksetzer nur in Trendrichtung kaufen/verkaufen (über VWAP und Tag im Plus nur Long, umgekehrt nur Short)."),
    ("K4", "Noise-Area + Schluss-Momentum", "Neu (Kombi)", "Eigene Kombination: Noise-Area-Signale nur in Richtung der ersten halben Stunde (Gao-Signal)."),
]
STRAT_IDS = [s[0] for s in STRATS]


def slot_of(ts):
    t = dt.datetime.fromtimestamp(ts, dt.timezone.utc).astimezone(NY)
    if t.weekday() >= 5:
        return None, None
    m = t.hour * 60 + t.minute - 570
    if m < 0 or m >= 390:
        return None, None
    return t.date().isoformat(), m // 5


def split_days(candles, partial=False):
    """candles [[ts,o,h,l,c,v],...] -> {date: [Kerzen ab 9:30]}; partial=True: angefangener Tag erlaubt."""
    days = {}
    for ts, o, h, l, c, v in candles:
        d, k = slot_of(ts)
        if d is None:
            continue
        days.setdefault(d, [None] * 78)[k] = (ts, float(o), float(h), float(l), float(c), float(v or 0))
    out = {}
    for d, bars in days.items():
        # Lücken mit letzter Kerze füllen (flach), Tage mit < 60 Kerzen weglassen
        if bars[0] is None or (not partial and sum(b is not None for b in bars) < 60):
            continue
        if partial:
            bars = bars[:max(i for i, b in enumerate(bars) if b is not None) + 1]
        last = bars[0]
        for i, b in enumerate(bars):
            if b is None:
                bars[i] = (last[0] + 300, last[4], last[4], last[4], last[4], 0.0)
            last = bars[i]
        out[d] = bars
    return dict(sorted(out.items()))


def fee_chf(sym, notional_usd, fx):
    if sym in CRYPTO:
        return notional_usd * 0.0015 * fx
    return (1.0 + notional_usd * 0.0005) * fx


# ---------- Indikatoren ----------
def vwap_series(bars):
    out, pv, vv = [], 0.0, 0.0
    for _, o, h, l, c, v in bars:
        w = v if v > 0 else 1.0
        pv += (h + l + c) / 3 * w
        vv += w
        out.append(pv / vv)
    return out


def rsi_series(closes, n=2):
    out = [50.0] * len(closes)
    ag = al = None
    for i in range(1, len(closes)):
        ch = closes[i] - closes[i - 1]
        g, lo = max(ch, 0), max(-ch, 0)
        if ag is None:
            ag, al = g, lo
        else:
            ag = (ag * (n - 1) + g) / n
            al = (al * (n - 1) + lo) / n
        out[i] = 100.0 if al == 0 else 100 - 100 / (1 + ag / al)
    return out


def boll(closes, i, n=20, k=2.0):
    if i + 1 < n:
        return None
    w = closes[i + 1 - n:i + 1]
    m = sum(w) / n
    sd = st.pstdev(w)
    return m - k * sd, m, m + k * sd


class Day:
    def __init__(self, sym, date, bars, ctx, rmult=None):
        self.sym, self.date, self.bars, self.ctx = sym, date, bars, ctx
        self.o = bars[0][1]
        self.closes = [b[4] for b in bars]
        self.vwap = vwap_series(bars)
        self.rsi2 = rsi_series(self.closes, 2)
        self.prev = ctx.get("prevClose") or self.o
        self.R = max(ctx.get("R") or self.o * 0.004, self.o * 0.0015) * (R_MULT if rmult is None else rmult)  # 1R Stop-Abstand
        sig = ctx.get("noise")  # 78 Werte: Ø |Close/Open-1| der letzten 14 Tage
        hi_ref, lo_ref = max(self.o, self.prev), min(self.o, self.prev)
        self.ub = [hi_ref * (1 + s) for s in sig] if sig else None
        self.lb = [lo_ref * (1 - s) for s in sig] if sig else None
        self.or15 = (max(b[2] for b in bars[:3]), min(b[3] for b in bars[:3]))
        self.gao = (self.closes[5] / self.prev - 1) if len(self.closes) > 5 else 0.0  # bis 10:00

    def noise_sig(self, i):
        if not self.ub:
            return 0
        c = self.closes[i]
        return 1 if c > self.ub[i] else -1 if c < self.lb[i] else 0

    def orb_sig(self, i):
        c = self.closes[i]
        return 1 if c > self.or15[0] else -1 if c < self.or15[1] else 0


def is_check(i):  # Kerze schliesst um :00 oder :30
    return i % 6 == 5


def entry_signal(sid, D, i, pos_count, rng):
    """Gibt (side, stop, target) oder None zurück. Einstieg zum Open der Kerze i+1."""
    c, R, b = D.closes[i], D.R, D.bars[i]
    vw = D.vwap[i]
    dayret = c / D.prev - 1
    if sid == "B0":
        if i == 5:
            s = rng.choice((1, -1))
            return s, None, 2.0
        return None
    if sid == "B1":
        return (1, -1e9, None) if i == 0 and pos_count == 0 else None
    if sid == "S1":
        if i == 0 and pos_count == 0:
            o, h, l, cl = D.bars[0][1:5]
            if cl > o:
                return 1, l, 10.0
            if cl < o:
                return -1, h, 10.0
        return None
    if sid in ("S2", "K1"):
        if 3 <= i <= 29 and pos_count == 0:
            s = D.orb_sig(i)
            if s and (sid == "S2" or ((c > vw) == (s > 0) and (dayret > 0) == (s > 0))):
                return s, D.or15[1] if s > 0 else D.or15[0], 2.0
        return None
    if sid == "S3":
        if 1 <= i <= LAST_ENTRY_SLOT and pos_count < 10:
            return (1 if c > vw else -1), "R2", None
        return None
    if sid in ("S4", "K4"):
        if is_check(i) and i <= LAST_ENTRY_SLOT:
            s = D.noise_sig(i)
            if s and (sid == "S4" or (i > 5 and (D.gao > 0) == (s > 0))):
                return s, "R2", None
        return None
    if sid == "S5":
        if i == 71 and D.gao != 0:
            return (1 if D.gao > 0 else -1), "R2", None
        return None
    if sid in ("S6", "K3"):
        if 3 <= i <= 66 and pos_count < 4:
            r = D.rsi2[i]
            s = 1 if r < 5 else -1 if r > 95 else 0
            if s and sid == "K3" and not ((c > vw and dayret > 0) if s > 0 else (c < vw and dayret < 0)):
                s = 0
            if s:
                return s, "R1", None
        return None
    if sid == "S7":
        if 19 <= i <= 66 and pos_count < 4:
            bb = boll(D.closes, i)
            if bb:
                if c < bb[0]:
                    return 1, "R1", None
                if c > bb[2]:
                    return -1, "R1", None
        return None
    if sid == "S8":
        if i == 2 and pos_count == 0:
            gap = D.o / D.prev - 1
            if abs(gap) > 0.005:
                s = 1 if gap > 0 else -1
                if (c - D.o) * s > 0:
                    lo = min(x[3] for x in D.bars[:3]); hi = max(x[2] for x in D.bars[:3])
                    return s, lo if s > 0 else hi, 2.0
        return None
    if sid == "K2":
        if is_check(i) and i <= LAST_ENTRY_SLOT:
            v = (1 if c > vw else -1) + D.orb_sig(i) + D.noise_sig(i)
            if abs(v) >= 2:
                return (1 if v > 0 else -1), "R2", None
        return None
    return None


def exit_signal(sid, D, i, side):
    c, vw = D.closes[i], D.vwap[i]
    if sid == "S3":
        return (c < vw) if side > 0 else (c > vw)
    if sid in ("S4", "K4"):
        if not is_check(i) or not D.ub:
            return False
        return c < max(D.ub[i], vw) if side > 0 else c > min(D.lb[i], vw)
    if sid in ("S6", "K3"):
        return D.rsi2[i] > 50 if side > 0 else D.rsi2[i] < 50
    if sid == "S7":
        bb = boll(D.closes, i)
        return bool(bb) and ((c >= bb[1]) if side > 0 else (c <= bb[1]))
    if sid == "K2":
        if not is_check(i):
            return False
        v = (1 if c > vw else -1) + D.orb_sig(i) + D.noise_sig(i)
        return v <= 0 if side > 0 else v >= 0
    return False


def run_day(sid, sym, date, bars, ctx, fx, upto=None, opt=None):
    """Simuliert einen Tag (oder bis Kerze 'upto', für live). Gibt Trades zurück (offene als open=True)."""
    o_ = opt or {}
    D = Day(sym, date, bars, ctx, o_.get("r"))
    ff = o_.get("ff", FEE_FILTER)
    tmul = o_.get("t", 1.0)
    cap = o_.get("cap", MAX_NOTIONAL_CHF)
    trend = o_.get("trend", False)
    rng = random.Random(f"{date}-{sym}-{sid}")
    n = len(bars) if upto is None else min(upto + 1, len(bars))
    trades, pos, pending = [], None, None
    for i in range(n):
        ts, o, h, l, c, v = bars[i]
        if pending is not None and pos is None:
            side, stop, tgt = pending
            entry = o
            if stop == "R1":
                stop = entry - side * D.R
            elif stop == "R2":
                stop = entry - side * 2 * D.R
            elif stop is None:
                stop = entry - side * D.R
            dist = abs(entry - stop) if stop > -1e8 else D.R * 3
            if dist > 0 and (side > 0 and stop < entry or side < 0 and stop > entry or stop <= -1e8):
                qty = min(RISK_CHF / (dist * fx), cap / (entry * fx))
                target = entry + side * tgt * tmul * dist if tgt else None
                if ff is not None and 2 * fee_chf(sym, qty * entry, fx) > ff * qty * dist * fx:
                    pending = None
                    continue
                pos = {"side": side, "entry": entry, "stop": stop, "target": target, "qty": qty, "i": i, "ts": ts}
            pending = None
        if pos:
            ex = why = None
            s = pos["side"]
            if pos["stop"] > -1e8 and ((s > 0 and l <= pos["stop"]) or (s < 0 and h >= pos["stop"])):
                ex, why = (min(o, pos["stop"]) if s > 0 else max(o, pos["stop"])), "Stop"
            elif pos["target"] and ((s > 0 and h >= pos["target"]) or (s < 0 and l <= pos["target"])):
                ex, why = (max(o, pos["target"]) if s > 0 else min(o, pos["target"])), "Ziel"
            elif i >= EXIT_SLOT:
                ex, why = c, "Schluss"
            elif exit_signal(sid, D, i, s):
                ex, why = c, "Signal"
            if ex is not None:
                trades.append(_trade(sid, sym, date, pos, ex, why, bars[i][0], fx))
                pos = None
                if why == "Signal" and sid in ("S3",):
                    pending = entry_signal(sid, D, i, sum(1 for t in trades), rng) if i <= LAST_ENTRY_SLOT else None
                continue
        if pos is None and pending is None and i < EXIT_SLOT:
            if i <= LAST_ENTRY_SLOT or sid == "S5":
                pending = entry_signal(sid, D, i, len(trades), rng)
                if pending and trend and pending[0] * (D.closes[i] - D.prev) < 0:
                    pending = None
    if pos:
        t = _trade(sid, sym, date, pos, bars[n - 1][4], "offen", bars[n - 1][0], fx)
        t["open"] = True
        trades.append(t)
    return trades


def _trade(sid, sym, date, pos, ex, why, ts, fx):
    s, q = pos["side"], pos["qty"]
    gross = (ex - pos["entry"]) * s * q * fx
    fees = fee_chf(sym, q * pos["entry"], fx) + fee_chf(sym, q * ex, fx)
    return {"s": sid, "m": sym, "d": date, "side": "Long" if s > 0 else "Short", "in": round(pos["entry"], 4),
            "out": round(ex, 4), "t0": pos["ts"], "t1": ts, "why": why, "gross": round(gross, 3),
            "fees": round(fees, 3), "pnl": round(gross - fees, 3)}


def day_context(sym, days, date):
    """Kontext für einen Tag aus den Vortagen: prevClose, R, Noise-Bänder (14 Tage)."""
    prev = [d for d in days if d < date]
    if not prev:
        return {}
    p = days[prev[-1]]
    ranges = sorted(b[2] - b[3] for b in p)
    R = 4 * ranges[len(ranges) // 2]
    noise = None
    if len(prev) >= 14:
        last = [days[d] for d in prev[-14:]]
        noise = [sum(abs(x[k][4] / x[0][1] - 1) for x in last) / 14 for k in range(78)]
    return {"prevClose": p[-1][4], "R": R, "noise": noise}


# ---------- Statistik ----------
def stats(trades, n_tests=len(STRATS), start_equity=1000.0, boot=2000):
    closed = [t for t in trades if not t.get("open")]
    n = len(closed)
    if n == 0:
        return {"n": 0}
    p = [t["pnl"] for t in closed]
    wins = [x for x in p if x > 0]
    loss = [x for x in p if x <= 0]
    gross = sum(t["gross"] for t in closed)
    fees = sum(t["fees"] for t in closed)
    net = sum(p)
    mean = net / n
    sd = st.pstdev(p) if n > 1 else 0.0
    tval = mean / (sd / math.sqrt(n)) if sd > 0 else 0.0
    rng = random.Random(42)
    if n >= 5:
        hits = sum(1 for _ in range(boot) if sum(rng.choice(p) for _ in range(n)) / n <= 0)
        pval = (hits + 1) / (boot + 1)
    else:
        pval = 1.0
    # tägliche Kurve
    byday = {}
    for t in closed:
        byday[t["d"]] = byday.get(t["d"], 0) + t["pnl"]
    eq, peak, dd, curve = start_equity, start_equity, 0.0, []
    for d in sorted(byday):
        eq += byday[d]
        peak = max(peak, eq)
        dd = max(dd, peak - eq)
        curve.append([d, round(eq, 2)])
    dv = list(byday.values())
    sharpe = (st.mean(dv) / st.pstdev(dv) * math.sqrt(252)) if len(dv) > 2 and st.pstdev(dv) > 0 else 0.0
    weeks = {}
    for d, v in byday.items():
        y, w, _ = dt.date.fromisoformat(d).isocalendar()
        weeks[(y, w)] = weeks.get((y, w), 0) + v
    wk_pos = sum(1 for v in weeks.values() if v > 0) / len(weeks) if weeks else 0
    mk = {}
    for t in closed:
        mk[t["m"]] = mk.get(t["m"], 0) + t["pnl"]
    mk_pos = sum(1 for v in mk.values() if v > 0) / len(mk) if mk else 0
    pf = sum(wins) / abs(sum(loss)) if loss and sum(loss) != 0 else (99.0 if wins else 0.0)
    padj = min(1.0, pval * n_tests)
    # Robustheits-Score (eigene Kennzahl, 0–100)
    score = (40 * max(0.0, min(tval, 3.0)) / 3 + 25 * mk_pos + 20 * wk_pos + 15 * max(0.0, 1 - dd / 100.0))
    if net <= 0:
        score = min(score, 30)
    return {"n": n, "win": round(len(wins) / n * 100, 1), "avgWin": round(st.mean(wins), 2) if wins else 0,
            "avgLoss": round(st.mean(loss), 2) if loss else 0, "pf": round(pf, 2), "exp": round(mean, 3),
            "net": round(net, 2), "gross": round(gross, 2), "fees": round(fees, 2),
            "feeShare": round(fees / gross * 100, 1) if gross > 0 else None,
            "maxDD": round(dd, 2), "sharpe": round(sharpe, 2), "t": round(tval, 2), "p": round(pval, 4),
            "pAdj": round(padj, 4), "sig": padj < 0.05, "weeksPos": round(wk_pos * 100), "marketsPos": round(mk_pos * 100),
            "days": len(byday), "score": round(score) if n >= 30 else None, "curve": curve,
            "byMarket": {m: round(v, 2) for m, v in sorted(mk.items())}}
