#!/usr/bin/env python3
"""Обновляет twitter.json — Twitter/X IP ranges"""
import json, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_JSON = os.path.join(SCRIPT_DIR, "twitter.json")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_JSON

KNOWN_RANGES = [
    "199.59.148.0/22", "199.96.56.0/21", "199.193.112.0/21",
    "199.16.156.0/22",
]

HOSTS = ["x.com", "twitter.com", "api.x.com", "abs.twimg.com", "pbs.twimg.com"]

DNS_SERVER = "8.8.8.8"

v4 = set()
for c in KNOWN_RANGES:
    try:
        v4.add(str(ipaddress.ip_network(c, strict=False)))
    except ValueError:
        pass

for host in HOSTS:
    try:
        r = subprocess.run(["dig", "+short", host, f"@{DNS_SERVER}"], capture_output=True, text=True, timeout=10)
        for line in r.stdout.strip().split("\n"):
            line = line.strip().rstrip(".")
            try:
                addr = ipaddress.ip_address(line)
                if addr.version == 4:
                    v4.add(f"{addr}/32")
            except ValueError:
                pass
    except Exception:
        pass

entries = [{"hostname": c, "ip": "", "ips": []} for c in sorted(v4, key=lambda x: ipaddress.ip_network(x))]

with open(OUT, "w") as f:
    json.dump(entries, f, indent=2, ensure_ascii=False)

print(f"Updated {OUT}: {len(entries)} IPv4 ranges")