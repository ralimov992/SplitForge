#!/usr/bin/env python3
"""Обновляет facebook.txt — Facebook/Meta IP ranges.

KNOWN cleaned 2026-12-04: removed non-Meta prefixes (MCSNet, MyRepublic,
Hivelocity, Cloudflare, Akamai, GCP, Take2, COTELCAM, IANA-BLK, etc.).
Only AS32934 / AS54115 Facebook ranges kept as static seed.
"""
import json, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "facebook.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network, add_address, resolve_host

# Meta / Facebook (AS32934, AS54115) — verified RIPEstat 2026-12-04
KNOWN_RANGES = [
    "31.13.24.0/21", "31.13.64.0/18",
    "57.144.0.0/16",
    "66.220.144.0/20",
    "69.63.176.0/20", "69.171.224.0/19",
    "103.4.96.0/22", "157.240.0.0/16", "173.252.64.0/18",
    "179.60.192.0/22", "185.60.216.0/22",
    "199.201.64.0/22", "204.15.20.0/22",
]

DNS_HOSTS = [
    "facebook.com", "www.facebook.com", "graph.facebook.com",
    "instagram.com", "www.instagram.com", "static.xx.fbcdn.net",
]

v4 = set()
v6 = set()
for c in KNOWN_RANGES:
    add_network(v4, v6, c)

for host in DNS_HOSTS:
    for addr in resolve_host(host):
        add_address(v4, v6, addr, covered=KNOWN_RANGES)

if not v4 and not v6:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

write_service_lists(OUT, v4, v6=v6)
