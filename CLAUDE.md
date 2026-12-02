# Paper-Trading Journal (nur Spielgeld) – Branch `trading` im Repo Luminos37/lumeno-videos

Oskars Paper-Trading-Konto: 1'000 CHF Spielgeld, Märkte BTC, ETH, AAPL, TSLA, SPY. Keine echten Orders.
Alle Texte auf Deutsch (Schweizer Schreibweise, ss statt ß).

## Aufbau
- Anzeige: Lumeno-App https://luminos37.github.io/lumeno-videos/#seite-trading (Tab «Trading», `index.html` auf `main`). Sie liest `data/*.json` und `data/lab/*.json` aus DIESEM Branch über raw.githubusercontent.com. Kein Sync nötig.
- Workflows auf `main`: `trading-tick.yml` (alle 15 Min. zur US-Börsenzeit: `scripts/tick.py` holt Kurse von Coinbase/Yahoo nach `data/prices.json`, schliesst Positionen bei Stop/Ziel und ab 15:50 New York alles, rechnet den Kontowert, rechnet das Labor für heute) und `trading-lab.yml` (täglich nach Börsenschluss: `scripts/lab_run.py`, 14 Strategien auf 60 Tagen, Ranking mit/ohne Gebühren, Live-Vorwärtstest).
- Claude handelt 1× pro Börsentag (15:40 Zürich) und macht samstags den Wochenbericht – immer über `scripts/journal.py`. JSON nie von Hand ändern, Kurse nie erfinden.
- Die alte claude.ai-App wird NICHT mehr aktualisiert (kein db_write, spart Limit).

## Ablauf für Claude
1. `git clone --depth 20 --branch trading https://github.com/Luminos37/lumeno-videos` (nur dieser Branch, keine Videos), dann `python scripts/journal.py status`.
2. Analysieren mit den 5-Min-Kerzen aus `data/prices.json` (Python), Regeln aus `data/rules.json`, Labor aus `data/lab/results.json` und `data/lab/today.json`.
3. Handeln mit `journal.py open/close`, fehlende Lektionen mit `journal.py lesson` nachtragen, `journal.py learn` für neue Erkenntnisse.
4. `journal.py log --title ... --summary ...` (Marktlage, Entscheide mit Begründung, Labor-Bezug, auch warum nicht gehandelt).
5. Commit + Push auf `trading`: `git add data && git commit -m "..." && git push origin HEAD:trading`. Bei Ablehnung: `git pull --rebase origin trading`; bei Konflikt in data/: `git rebase --abort`, `git reset --hard origin/trading` und die journal.py-Befehle neu ausführen.
