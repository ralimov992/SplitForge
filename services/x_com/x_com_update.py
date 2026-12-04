#!/usr/bin/env python3
"""Обновляет x.com.json — Twitter/X IP ranges (Cloudflare CDN + собственные диапазоны + DNS)"""
import json, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "x_com.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network, add_address, resolve_host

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
v6 = set()
for c in KNOWN_RANGES:
    add_network(v4, v6, c)

for host in HOSTS:
    for addr in resolve_host(host):
        add_address(v4, v6, addr, covered=KNOWN_RANGES)

if not v4 and not v6:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

write_service_lists(OUT, v4, v6=v6)
