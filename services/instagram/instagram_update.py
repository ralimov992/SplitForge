#!/usr/bin/env python3
"""Обновляет instagram.txt — Instagram/Meta IP ranges"""
import json, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "instagram.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network, add_address, resolve_host

# Meta/Instagram собственные диапазоны (общие с Facebook)
KNOWN_RANGES = [
    "31.13.24.0/21", "31.13.64.0/18", "31.13.64.0/19",
    "66.220.144.0/20", "66.112.176.0/20", "66.96.224.0/19",
    "69.63.176.0/20", "69.171.224.0/19", "69.30.0.0/18",
    "69.162.128.0/18", "69.195.160.0/19", "69.197.128.0/18",
    "69.50.192.0/19", "69.48.216.0/21",
    "69.192.0.0/17", "69.192.0.0/16",
    "103.4.96.0/22", "157.240.0.0/16", "173.252.64.0/18",
    "173.252.192.0/18", "179.60.192.0/22", "179.60.196.0/22",
    "185.60.216.0/22", "185.188.28.0/22", "199.201.64.0/22",
    "204.15.20.0/22",
]

DNS_HOSTS = [
    "instagram.com", "www.instagram.com",
    "i.instagram.com", "graph.instagram.com",
    "scontent.cdninstagram.com", "static.cdninstagram.com",
    "cdninstagram.com",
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
