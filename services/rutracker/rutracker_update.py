#!/usr/bin/env python3
"""Обновляет rutracker.txt — RuTracker mirrors и домены"""
import json, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "rutracker.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network, add_address, resolve_host

# RuTracker не опубликовывает CIDR от ASN — используем только DNS-резолвинг известных зеркал
DNS_HOSTS = [
    "rutracker.org", "rutracker.net", "rutracker.nl",
    "rutracker.top", "rutracker.wiki", "rutracker.cc",
    "rutracker.se", "rutracker.me",
    "static.rutracker.org",
]

v4 = set()

v6 = set()
for host in DNS_HOSTS:
    for addr in resolve_host(host):
        add_address(v4, v6, addr)

if not v4 and not v6:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

write_service_lists(OUT, v4, v6=v6)
