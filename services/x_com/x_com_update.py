#!/usr/bin/env python3
"""Обновляет x.com.json — Twitter/X IP ranges (Cloudflare CDN + собственные диапазоны + DNS)"""
import json, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "x_com.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

KNOWN_RANGES = [
    # Известные Twitter/X CIDR-диапазоны
    "199.59.148.0/22",
    "199.96.56.0/21",
    "199.193.112.0/21",
    "199.16.156.0/22",
    # Cloudflare CDN (x.com основной)
    "172.64.0.0/13",
    "172.67.0.0/16",
    "162.158.0.0/15",
    "162.159.0.0/16",
    "104.18.0.0/16",
    "104.16.0.0/16",
]

HOSTS = [
    "x.com",
    "twitter.com",
    "api.x.com",
    "abs.twimg.com",
    "pbs.twimg.com",
    "t.co",
    "syndication.twitter.com",
    "pbs.twimg.com",
    "video.twimg.com",
]

v4 = set()
for c in KNOWN_RANGES:
    try:
        v4.add(str(ipaddress.ip_network(c, strict=False)))
    except ValueError:
        pass

for host in HOSTS:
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
                if addr.version == 4 and not any(
                    addr in ipaddress.ip_network(c, strict=False) for c in KNOWN_RANGES
                ):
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