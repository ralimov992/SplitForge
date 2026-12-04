#!/usr/bin/env python3
"""Обновляет linkedin.txt — LinkedIn IP ranges"""
import json, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "linkedin.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network, add_address, resolve_host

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
