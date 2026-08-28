#!/usr/bin/env python3
"""Обновляет linkedin.json — LinkedIn IP ranges"""
import json, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_JSON = os.path.join(SCRIPT_DIR, "linkedin.json")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_JSON

# LinkedIn собственные + CDN диапазоны
KNOWN_RANGES = [
    # LinkedIn infra
    "130.211.0.0/16", "104.18.0.0/16", "172.64.0.0/13",
    # Fastly CDN (media.linkedin.com)
    "146.75.0.0/17", "151.101.0.0/16",
]

DNS_HOSTS = [
    "linkedin.com", "www.linkedin.com",
    "api.linkedin.com", "static.licdn.com",
    "media.licdn.com", "platform.linkedin.com",
    "learn.linkedin.com", "snap.licdn.com",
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