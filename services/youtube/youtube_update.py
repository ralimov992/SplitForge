#!/usr/bin/env python3
"""Обновляет youtube.txt — YouTube/Google CDN ranges"""
import json, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "youtube.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network, add_address, resolve_host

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
v6 = set()
for c in KNOWN_RANGES:
    add_network(v4, v6, c)

for host in DNS_HOSTS:
    for addr in resolve_host(host):
        add_address(v4, v6, addr)

if not v4 and not v6:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

write_service_lists(OUT, v4, v6=v6)
