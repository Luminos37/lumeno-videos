# Simulation: 100 zufällige 4-Monats-Zeiträume (2016–2026), Strategie startet jeweils ohne Position, nur mit Daten bis zum jeweiligen Tag.
# Braucht bars.json.gz aus Branch trading-bars und die Funktionen aus der Swing-Optimierung.
import json, gzip, random, datetime as dt, statistics as st, warnings
warnings.filterwarnings("ignore")
exec(open("/tmp/swing.py").read().split("SYMS=[")[0])
SYMS=["SPY","QQQ","AAPL","TSLA","BTC","ETH"]; P={"n":55,"x":10}
day=lambda ts: dt.datetime.fromtimestamp(ts,dt.timezone.utc).date().isoformat()
SIG={}; DATES={}
for s in SYMS:
    bars=d[s]; DATES[s]=[day(b[0]) for b in bars]
    SIG[s]=[(a,b) for a,b in signals("Donchian",bars,P)]
def price_on_or_after(s,date):
    ds=DATES[s]
    for i,x in enumerate(ds):
        if x>=date: return i
    return len(ds)-1
def run(start,end):
    ev=[]
    for s in SYMS:
        bars=d[s]
        for a,b in SIG[s]:
            t0=DATES[s][a]
            if not (start<=t0<end): continue
            t1=DATES[s][b] if b<len(bars) else end
            forced=False
            if t1>=end:
                bi=price_on_or_after(s,end); t1=DATES[s][bi]; forced=True; px1=bars[bi][1]
            else: px1=bars[b][1]
            ev.append((t0,t1,s,bars[a][1],px1,forced))
    ev.sort(); eq=1000.0; open_=[]; n=0; wins=0; fees=0
    for t0,t1,s,o0,o1,f in ev:
        for x in [x for x in open_ if x[0]<=t0]: eq+=x[1]; open_.remove(x)
        if len(open_)>=2: continue
        notional=eq/2; qty=notional/(o0*FX); g=(o1-o0)*qty*FX; fe=fee(s,qty*o0)+fee(s,qty*o1)
        open_.append((t1,g-fe)); n+=1; wins+=g-fe>0; fees+=fe
    for x in open_: eq+=x[1]
    return eq,n,wins,fees
def buyhold(start,end):
    v=0
    for s in SYMS:
        i0=price_on_or_after(s,start); i1=price_on_or_after(s,end)
        v+=1000/6*d[s][i1][1]/d[s][i0][1]
    return v
rng=random.Random(2026)
first=dt.date(2016,1,4); last=dt.date(2026,12,3)-dt.timedelta(days=122)
runs=[]
for k in range(100):
    s=first+dt.timedelta(days=rng.randrange((last-first).days)); e=s+dt.timedelta(days=122)
    eq,n,w,f=run(s.isoformat(),e.isoformat()); bh=buyhold(s.isoformat(),e.isoformat())
    runs.append({"start":s.isoformat(),"end":e.isoformat(),"end_chf":round(eq,2),"pnl":round(eq-1000,2),"trades":n,"wins":w,"fees":round(f,2),"bh":round(bh-1000,2),"oos":s.isoformat()>="2023-01-01"})
p=[r["pnl"] for r in runs]; b=[r["bh"] for r in runs]
def q(x,pc): x=sorted(x); return x[int(pc*(len(x)-1))]
summary={"n":100,"months":4,"mean":round(st.mean(p),2),"median":round(st.median(p),2),"posShare":sum(x>0 for x in p),"best":max(p),"worst":min(p),
 "p10":q(p,.1),"p90":q(p,.9),"avgTrades":round(st.mean(r["trades"] for r in runs),1),"noTrade":sum(r["trades"]==0 for r in runs),
 "bhMean":round(st.mean(b),2),"bhPos":sum(x>0 for x in b),"bhWorst":min(b),"beatBH":sum(r["pnl"]>r["bh"] for r in runs),
 "oosN":sum(r["oos"] for r in runs),"oosMean":round(st.mean([r["pnl"] for r in runs if r["oos"]]),2) if any(r["oos"] for r in runs) else None,
 "isMean":round(st.mean([r["pnl"] for r in runs if not r["oos"]]),2)}
print(json.dumps(summary,indent=0))
json.dump({"summary":summary,"runs":sorted(runs,key=lambda r:r["start"]),"seed":2026,"created":"2026-12-03"},open("/tmp/mc.json","w"),ensure_ascii=False)
