#!/usr/bin/env python3
"""Обновляет gcp.txt — Google Cloud IP ranges"""
import json, urllib.request, ipaddress, os, sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "gcp.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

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

if not v4:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

# Merge adjacent/overlapping prefixes: same coverage, ~4x fewer lines
v4 = [str(n) for n in ipaddress.collapse_addresses(ipaddress.ip_network(x) for x in v4)]

with open(OUT, "w") as f:
    f.write("\n".join(v4) + "\n")

print(f"Updated {OUT}: {len(v4)} IPv4 ranges")