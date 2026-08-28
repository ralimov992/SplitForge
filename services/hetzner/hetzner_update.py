#!/usr/bin/env python3
"""Обновляет hetzner.json — Hetzner IP диапазоны (AS24940)"""
import json, urllib.request, ipaddress, os, sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_JSON = os.path.join(SCRIPT_DIR, "hetzner.json")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_JSON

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

entries = [{"hostname": c, "ip": "", "ips": []} for c in sorted(v4, key=lambda x: ipaddress.ip_network(x))]

with open(OUT, "w") as f:
    json.dump(entries, f, indent=2, ensure_ascii=False)

print(f"Updated {OUT}: {len(entries)} IPv4 ranges")