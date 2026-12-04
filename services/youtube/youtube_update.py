#!/usr/bin/env python3
"""Обновляет youtube.txt — YouTube/Google CDN ranges + AS36040 BGP.

Static list cleaned 2026-12-04: removed Microsoft 204.79.*, ZenFi 136.22.0.0/16,
XL Axiata 140.213.0.0/16, and over-broad GCP 136.112.0.0/12.
AS36040 (YOUTUBE) added for dedicated YouTube announcements.
"""
import json, urllib.request, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "youtube.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network, add_address, resolve_host

# Google LLC (AS15169) ranges commonly used by YouTube / googlevideo (verified 2026-12-04)
KNOWN_RANGES = [
    "142.250.0.0/15", "172.217.0.0/16", "172.253.0.0/16",
    "216.58.192.0/19", "216.239.32.0/20",
    "108.177.8.0/21", "108.177.96.0/19", "108.177.112.0/20",
    "74.125.0.0/16", "209.85.128.0/17", "209.85.224.0/19",
    "64.233.160.0/19", "66.102.0.0/20", "66.249.64.0/19",
    "72.14.192.0/18", "173.194.0.0/16",
    "192.178.0.0/16", "192.179.0.0/16",
]

ASNS = ["AS36040"]
DNS_HOSTS = [
    "youtube.com", "www.youtube.com", "yt3.ggpht.com",
    "yt3.googleusercontent.com", "fonts.gstatic.com",
]

v4 = set()
v6 = set()
for c in KNOWN_RANGES:
    add_network(v4, v6, c)

for asn in ASNS:
    try:
        data = json.loads(urllib.request.urlopen(
            f"https://stat.ripe.net/data/announced-prefixes/data.json?resource={asn}", timeout=30).read())
        for p in data.get("data", {}).get("prefixes", []):
            try:
                net = ipaddress.ip_network(p["prefix"], strict=False)
                if net.version == 4:
                    v4.add(str(net))
                else:
                    v6.add(str(net))
            except (ValueError, KeyError):
                pass
    except Exception as e:
        print(f"Warning: RIPEstat {asn} failed: {e}", file=sys.stderr)

covered = list(v4) + list(v6)
for host in DNS_HOSTS:
    for addr in resolve_host(host):
        add_address(v4, v6, addr, covered=covered)

if not v4 and not v6:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

write_service_lists(OUT, v4, v6=v6)
