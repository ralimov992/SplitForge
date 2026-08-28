#!/usr/bin/env python3
"""Обновляет aws.json из ip-ranges.amazonaws.com/ip-ranges.json"""
import json, urllib.request, ipaddress, os, sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_JSON = os.path.join(SCRIPT_DIR, "aws.json")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_JSON

data = json.loads(urllib.request.urlopen("https://ip-ranges.amazonaws.com/ip-ranges.json", timeout=30).read())

v4 = set()
for entry in data.get("prefixes", []):
    try:
        net = ipaddress.ip_network(entry["ip_prefix"], strict=False)
        if net.version == 4:
            v4.add(str(net))
    except (ValueError, KeyError):
        pass

entries = [{"hostname": c, "ip": "", "ips": []} for c in sorted(v4, key=lambda x: ipaddress.ip_network(x))]

with open(OUT, "w") as f:
    json.dump(entries, f, indent=2, ensure_ascii=False)

print(f"Updated {OUT}: {len(entries)} IPv4 ranges")