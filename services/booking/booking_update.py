#!/usr/bin/env python3
"""Update booking.txt — Booking.com IP ranges (AS43996/AS202196 + DNS).

Own ASNs announce partner/API space (docs also cite 5.57.16.0/23 and
5.57.18.0/23 for Supply XML). Public www/secure currently sit on CloudFront
(AS16509) — take RIPEstat covering ≤ /20 for those edges, not all of AWS.
Verified 2026-12-04 (#47).
"""
import os, sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "booking.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, collect_asn_prefixes, add_network, add_address, resolve_host, covering_prefix

ASNS = ["AS43996", "AS202196"]
HOSTS = [
    "booking.com",
    "www.booking.com",
    "secure.booking.com",
    "account.booking.com",
    "admin.booking.com",
    "supply-xml.booking.com",
    "secure-supply-xml.booking.com",
]


v4 = set()
v6 = set()
collect_asn_prefixes(v4, v6, ASNS)

resolved = []
for host in HOSTS:
    for addr in resolve_host(host):
        resolved.append(addr)
        prefix = covering_prefix(addr)
        if prefix:
            add_network(v4, v6, prefix)
        else:
            add_address(v4, v6, addr)

covered = list(v4) + list(v6)
for addr in resolved:
    add_address(v4, v6, addr, covered=covered)

if not v4 and not v6:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

write_service_lists(OUT, v4, v6=v6)
