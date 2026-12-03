"""Speichert Kursdaten für die Optimierung: 60 Tage 5-Min (Yahoo/Coinbase) + Tagesdaten seit 2015 (Yahoo)."""
import json, gzip, os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import lab_run
out = {"m5": {}, "d1": {}}
for s in ("AAPL", "TSLA", "SPY"):
    out["m5"][s] = lab_run.yahoo(s)
for s in ("BTC", "ETH"):
    out["m5"][s] = lab_run.coinbase(s)
for name, t in {"AAPL": "AAPL", "TSLA": "TSLA", "SPY": "SPY", "QQQ": "QQQ", "BTC": "BTC-USD", "ETH": "ETH-USD"}.items():
    j = lab_run.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?interval=1d&period1=1420070400&period2={int(time.time())}")["chart"]["result"][0]
    q = j["indicators"]["quote"][0]
    out["d1"][name] = [[ts, q["open"][i], q["high"][i], q["low"][i], q["close"][i], q["volume"][i]] for i, ts in enumerate(j["timestamp"]) if q["close"][i] is not None]
    time.sleep(1)
os.makedirs("bars", exist_ok=True)
with gzip.open("bars/bars.json.gz", "wt") as f:
    json.dump(out, f, separators=(",", ":"))
print({k: {s: len(v) for s, v in d.items()} for k, d in out.items()})
