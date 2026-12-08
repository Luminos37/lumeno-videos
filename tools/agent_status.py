#!/usr/bin/env python3
"""Trägt den Stand eines Thronn-Agenten in agenten.json ein (wird in der App angezeigt).

Beispiele:
  python tools/agent_status.py --id nova --status ok --text "Projektstand nachgeführt" --next "Phase 1 am PC starten"
  python tools/agent_status.py --id kontrolle --status warnung --text "Trading-Agent lief heute nicht"
  python tools/agent_status.py --id trading --status fehler --text "..." --pruefung "Kontrolle 21:47: keine Daten seit 2 Tagen"
Status: ok | warnung | fehler | neu
"""
import argparse, json, os, sys
from datetime import datetime
try:
    from zoneinfo import ZoneInfo
    TZ = ZoneInfo("Europe/Zurich")
except Exception:
    TZ = None

P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "agenten.json")
a = argparse.ArgumentParser()
a.add_argument("--id", required=True)
a.add_argument("--status", choices=["ok", "warnung", "fehler", "neu"])
a.add_argument("--text", help="kurze Zusammenfassung des letzten Laufs (1-2 Sätze)")
a.add_argument("--next", action="append", help="nächster Schritt (mehrmals möglich, ersetzt die alte Liste)")
a.add_argument("--pruefung", help="Ergebnis der Kontrolle zu diesem Agenten")
a.add_argument("--kein-lauf", action="store_true", help="Laufzeit nicht setzen (z. B. wenn nur die Kontrolle prüft)")
o = a.parse_args()

d = json.load(open(P, encoding="utf-8"))
now = datetime.now(TZ) if TZ else datetime.now()
ts = now.strftime("%d.%m.%Y %H:%M")
items = {x["id"]: x for x in d["agenten"]}
if o.id == "kontrolle":
    e = d["kontrolle"]
elif o.id in items:
    e = items[o.id]
else:
    sys.exit("Unbekannte Agenten-ID: " + o.id + " (erlaubt: kontrolle, " + ", ".join(items) + ")")
if o.status: e["status"] = o.status
if o.text: e["text"] = o.text.strip()
if o.next: e["naechste"] = [s.strip() for s in o.next if s.strip()]
if o.pruefung is not None:
    e["pruefung"] = o.pruefung.strip(); e["geprueft"] = ts
if not o.kein_lauf and (o.text or o.status) and o.pruefung is None:
    e["letzter"] = ts
d["stand"] = ts
json.dump(d, open(P, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("OK", o.id, e.get("status"), ts)
