#!/usr/bin/env python3
"""Обновляет aws.txt из ip-ranges.amazonaws.com/ip-ranges.json"""
import json, urllib.request, ipaddress, os, sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "aws.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

data = json.loads(urllib.request.urlopen("https://ip-ranges.amazonaws.com/ip-ranges.json", timeout=30).read())

v4 = set()
for entry in data.get("prefixes", []):
    try:
        net = ipaddress.ip_network(entry["ip_prefix"], strict=False)
        if net.version == 4:
            v4.add(str(net))
    except (ValueError, KeyError):
        pass

if not v4:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

# Merge adjacent/overlapping prefixes: same coverage, ~4x fewer lines
v4 = [str(n) for n in ipaddress.collapse_addresses(ipaddress.ip_network(x) for x in v4)]

with open(OUT, "w") as f:
    f.write("\n".join(v4) + "\n")

print(f"Updated {OUT}: {len(v4)} IPv4 ranges")