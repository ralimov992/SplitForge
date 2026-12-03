#!/usr/bin/env python3
"""Обновляет twitter.txt — Twitter/X IP ranges"""
import json, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "twitter.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network, add_address, resolve_host

KNOWN_RANGES = [
    "199.59.148.0/22", "199.96.56.0/21", "199.193.112.0/21",
    "199.16.156.0/22",
]

HOSTS = ["x.com", "twitter.com", "api.x.com", "abs.twimg.com", "pbs.twimg.com"]


v4 = set()
v6 = set()
for c in KNOWN_RANGES:
    add_network(v4, v6, c)

for host in HOSTS:
    for addr in resolve_host(host):
        add_address(v4, v6, addr)

if not v4 and not v6:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

write_service_lists(OUT, v4, v6=v6)
