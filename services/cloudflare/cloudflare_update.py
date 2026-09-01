#!/usr/bin/env python3
"""Обновляет cloudflare.txt из ranges.cloudflare.com"""
import urllib.request, ipaddress, os, sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "cloudflare.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

v4 = set()

try:
    ranges = urllib.request.urlopen("https://www.cloudflare.com/ips-v4", timeout=15).read().decode()
    for line in ranges.strip().split("\n"):
        line = line.strip()
        if line:
            try:
                v4.add(str(ipaddress.ip_network(line, strict=False)))
            except ValueError:
                pass
except Exception:
    pass

extra = [
    "103.21.244.0/22", "103.22.200.0/22", "103.31.4.0/22",
    "108.162.192.0/18", "141.101.64.0/18",
    "162.158.0.0/15", "162.159.0.0/16",
    "172.64.0.0/13", "172.67.0.0/16",
    "173.245.48.0/20", "188.114.96.0/20",
    "190.93.240.0/20", "197.234.240.0/22",
    "198.41.128.0/17", "131.0.72.0/22",
]
for c in extra:
    try:
        v4.add(str(ipaddress.ip_network(c, strict=False)))
    except ValueError:
        pass

if not v4:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

with open(OUT, "w") as f:
    f.write("\n".join(sorted(v4, key=lambda x: ipaddress.ip_network(x))) + "\n")

print(f"Updated {OUT}: {len(v4)} IPv4 ranges")
