#!/usr/bin/env python3
"""Обновляет exa.txt — exa.ai IP ranges (DNS + Vercel CDN)"""
import json, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "exa.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network, add_address, resolve_host

# Vercel CDN диапазоны
VERCEL = ["64.239.0.0/16", "76.223.0.0/16", "76.76.21.0/24"]

HOSTS = [
    "exa.ai", "api.exa.ai", "docs.exa.ai",
    "dashboard.exa.ai", "search.exa.ai",
    "auth.exa.ai", "cdn.exa.ai",
]


v4 = set()
v6 = set()
for c in VERCEL:
    try:
        v4.add(str(ipaddress.ip_network(c, strict=False)))
    except ValueError:
        pass

for host in HOSTS:
    for addr in resolve_host(host):
        add_address(v4, v6, addr)

if not v4 and not v6:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

write_service_lists(OUT, v4, v6=v6)
