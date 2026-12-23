#!/usr/bin/env python3
"""Обновляет dropbox.txt — Dropbox IP ranges (AS19679 + DNS).

2026-12-04 audit: removed 136.22.128.0/19 (YouTube AS36040 / Google, not Dropbox).
AS19679 DROPBOX BGP + seed 162.125.0.0/16.
"""
import os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "dropbox.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, collect_asn_prefixes, add_network, add_address, resolve_host

ASNS = ["AS19679"]
KNOWN = ["162.125.0.0/16"]
HOSTS = ["dropbox.com", "www.dropbox.com", "content.dropboxapi.com", "api.dropboxapi.com"]


v4 = set()
v6 = set()
for c in KNOWN:
    add_network(v4, v6, c)

collect_asn_prefixes(v4, v6, ASNS)

for host in HOSTS:
    for addr in resolve_host(host):
        add_address(v4, v6, addr, covered=list(v4) + list(v6))

if not v4 and not v6:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

write_service_lists(OUT, v4, v6=v6)
