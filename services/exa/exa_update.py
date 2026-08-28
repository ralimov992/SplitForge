#!/usr/bin/env python3
"""Обновляет exa.json — exa.ai IP ranges (DNS + Vercel CDN)"""
import json, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_JSON = os.path.join(SCRIPT_DIR, "exa.json")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_JSON

# Vercel CDN диапазоны
VERCEL = ["64.239.0.0/16", "76.223.0.0/16", "76.76.21.0/24"]

HOSTS = [
    "exa.ai", "api.exa.ai", "docs.exa.ai",
    "dashboard.exa.ai", "search.exa.ai",
    "auth.exa.ai", "cdn.exa.ai",
]

DNS_SERVER = "8.8.8.8"

v4 = set()
for c in VERCEL:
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