#!/usr/bin/env python3
"""Обновляет gcp.json — Google Cloud IP ranges"""
import json, urllib.request, ipaddress, os, sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_JSON = os.path.join(SCRIPT_DIR, "gcp.json")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_JSON

# Google Cloud публикует свои диапазоны через JSON endpoint
# Источник: https://www.gstatic.com/ipranges/cloud.json
data = json.loads(urllib.request.urlopen("https://www.gstatic.com/ipranges/cloud.json", timeout=15).read())

v4 = set()
for entry in data.get("prefixes", []):
    p = entry.get("ipv4Prefix") or entry.get("ipv6Prefix")
    if p:
        try:
            net = ipaddress.ip_network(p, strict=False)
            if net.version == 4:
                v4.add(str(net))
        except ValueError:
            pass

entries = [{"hostname": c, "ip": "", "ips": []} for c in sorted(v4, key=lambda x: ipaddress.ip_network(x))]

with open(OUT, "w") as f:
    json.dump(entries, f, indent=2, ensure_ascii=False)

print(f"Updated {OUT}: {len(entries)} IPv4 ranges")