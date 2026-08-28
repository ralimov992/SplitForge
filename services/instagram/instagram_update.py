#!/usr/bin/env python3
"""Обновляет instagram.json — Instagram/Meta IP ranges"""
import json, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_JSON = os.path.join(SCRIPT_DIR, "instagram.json")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_JSON

# Meta/Instagram собственные диапазоны (общие с Facebook)
KNOWN_RANGES = [
    "31.13.24.0/21", "31.13.64.0/18", "31.13.64.0/19",
    "66.220.144.0/20", "66.112.176.0/20", "66.96.224.0/19",
    "69.63.176.0/20", "69.171.224.0/19", "69.30.0.0/18",
    "69.162.128.0/18", "69.195.160.0/19", "69.197.128.0/18",
    "69.50.192.0/19", "69.48.216.0/21",
    "69.192.0.0/17", "69.192.0.0/16",
    "103.4.96.0/22", "157.240.0.0/16", "173.252.64.0/18",
    "173.252.192.0/18", "179.60.192.0/22", "179.60.196.0/22",
    "185.60.216.0/22", "185.188.28.0/22", "199.201.64.0/22",
    "204.15.20.0/22",
]

DNS_HOSTS = [
    "instagram.com", "www.instagram.com",
    "i.instagram.com", "graph.instagram.com",
    "scontent.cdninstagram.com", "static.cdninstagram.com",
    "cdninstagram.com",
]

v4 = set()
for c in KNOWN_RANGES:
    try:
        v4.add(str(ipaddress.ip_network(c, strict=False)))
    except ValueError:
        pass

for host in DNS_HOSTS:
    try:
        r = subprocess.run(["dig", "+short", host, "@8.8.8.8"], capture_output=True, text=True, timeout=10)
        for line in r.stdout.strip().split("\n"):
            line = line.strip().rstrip(".")
            try:
                addr = ipaddress.ip_address(line)
                if addr.version == 4 and not any(
                    addr in ipaddress.ip_network(c, strict=False) for c in KNOWN_RANGES
                ):
                    v4.add(f"{addr}/32")
            except ValueError:
                pass
    except Exception:
        pass

entries = [{"hostname": c, "ip": "", "ips": []} for c in sorted(v4, key=lambda x: ipaddress.ip_network(x))]

with open(OUT, "w") as f:
    json.dump(entries, f, indent=2, ensure_ascii=False)

print(f"Updated {OUT}: {len(entries)} IPv4 ranges")