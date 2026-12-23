#!/usr/bin/env python3
"""Обновляет hetzner.txt — Hetzner IP диапазоны (AS24940 + AS213230).

AS213230 (HETZNER-CLOUD2-AS) added 2026-12-04: same org Hetzner Online GmbH.
"""
import os, sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "hetzner.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, collect_asn_prefixes, add_network, add_address, resolve_host

ASNS = ["AS24940", "AS213230"]

v4 = set()
v6 = set()
collect_asn_prefixes(v4, v6, ASNS)

if not v4 and not v6:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

write_service_lists(OUT, v4, v6=v6)
