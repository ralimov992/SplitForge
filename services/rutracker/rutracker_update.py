#!/usr/bin/env python3
"""Обновляет rutracker.json — RuTracker mirrors и домены"""
import json, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_JSON = os.path.join(SCRIPT_DIR, "rutracker.json")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_JSON

# RuTracker не опубликовывает CIDR от ASN — используем только DNS-резолвинг известных зеркал
DNS_HOSTS = [
    "rutracker.org", "rutracker.net", "rutracker.nl",
    "rutracker.top", "rutracker.wiki", "rutracker.cc",
    "rutracker.se", "rutracker.me",
    "static.rutracker.org",
]

v4 = set()

for host in DNS_HOSTS:
    try:
        r = subprocess.run(["dig", "+short", host, "@8.8.8.8"], capture_output=True, text=True, timeout=10)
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