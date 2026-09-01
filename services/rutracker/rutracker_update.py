#!/usr/bin/env python3
"""Обновляет rutracker.txt — RuTracker mirrors и домены"""
import json, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "rutracker.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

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
        r = None
        for _srv in ("8.8.8.8", ""):
            _cmd = ["dig", "+short", "+time=2", "+tries=1", host] + ([f"@{_srv}"] if _srv else [])
            try:
                r = subprocess.run(_cmd, capture_output=True, text=True, timeout=5)
                if r.returncode == 0 and r.stdout.strip():
                    break
            except Exception:
                r = None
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

if not v4:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

with open(OUT, "w") as f:
    f.write("\n".join(sorted(v4, key=lambda x: ipaddress.ip_network(x))) + "\n")

print(f"Updated {OUT}: {len(v4)} IPv4 ranges")