#!/usr/bin/env python3
"""Обновляет youtube.txt — YouTube/Google CDN ranges"""
import json, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "youtube.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

KNOWN_RANGES = [
    "142.250.0.0/15", "172.217.0.0/16", "172.253.0.0/16",
    "216.58.192.0/19", "216.239.32.0/20",
    "108.177.8.0/21", "108.177.96.0/19", "108.177.112.0/20",
    "74.125.0.0/16", "209.85.128.0/17", "209.85.224.0/19",
    "204.79.195.0/24", "204.79.196.0/22", "204.79.197.0/24",
    "64.233.160.0/19", "66.102.0.0/20", "66.249.64.0/19",
    "72.14.192.0/18", "173.194.0.0/16",
    "136.22.0.0/16", "140.213.0.0/16", "136.112.0.0/12",
    "192.178.0.0/16", "192.179.0.0/16",
]

DNS_HOSTS = [
    "youtube.com", "www.youtube.com", "yt3.ggpht.com",
    "yt3.googleusercontent.com", "fonts.gstatic.com",
]

v4 = set()
for c in KNOWN_RANGES:
    try:
        v4.add(str(ipaddress.ip_network(c, strict=False)))
    except ValueError:
        pass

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