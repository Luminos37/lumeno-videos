#!/bin/sh
# Nach jeder App-Änderung ausführen: setzt neue Version, damit Handys automatisch neu laden
V=$(date +%Y%m%d%H%M); echo $V > version.txt
sed -i -E "s/const APP_VERSION=\"[0-9]+\"/const APP_VERSION=\"$V\"/" index.html
