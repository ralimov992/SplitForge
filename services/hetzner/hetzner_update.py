#!/usr/bin/env python3
"""Обновляет hetzner.txt — Hetzner IP диапазоны (AS24940)"""
import json, urllib.request, ipaddress, os, sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "hetzner.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

# Источник: RIPE stat — BGP-анонсированные префиксы AS24940 (Hetzner Online GmbH)
url = "https://stat.ripe.net/data/announced-prefixes/data.json?resource=AS24940"
data = json.loads(urllib.request.urlopen(url, timeout=20).read())

v4 = set()
for p in data.get("data", {}).get("prefixes", []):
    try:
        net = ipaddress.ip_network(p["prefix"], strict=False)
        if net.version == 4:
            v4.add(str(net))
    except (ValueError, KeyError):
        pass

if not v4:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

with open(OUT, "w") as f:
    f.write("\n".join(sorted(v4, key=lambda x: ipaddress.ip_network(x))) + "\n")

print(f"Updated {OUT}: {len(v4)} IPv4 ranges")