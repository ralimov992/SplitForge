#!/usr/bin/env python3
"""Обновляет x_com.txt — Twitter/X IP ranges (AS13414 + DNS covering).

2026-12-04 audit:
- Removed 199.193.112.0/21 (Hivelocity AS29802, not Twitter).
- Removed Cloudflare /13–/16 static dumps (wider than /20 CDN policy).
- Seed with AS13414 BGP; DNS edges get RIPEstat covering ≤ /20.
"""
import ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "x_com.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, collect_asn_prefixes, add_network, add_address, resolve_host, covering_prefix

ASNS = ["AS13414"]
# Registry / announced Twitter-X seeds (verified 2026-12-04); /21 still TWITTER-NETWORK
KNOWN_RANGES = [
    "64.63.0.0/18",
    "188.64.224.0/21",
    "192.133.76.0/22",
    "199.16.156.0/22",
    "199.59.148.0/22",
    "199.96.56.0/21",
]

HOSTS = [
    "x.com",
    "twitter.com",
    "api.x.com",
    "abs.twimg.com",
    "pbs.twimg.com",
    "t.co",
    "syndication.twitter.com",
    "video.twimg.com",
]

v4 = set()
v6 = set()
for c in KNOWN_RANGES:
    add_network(v4, v6, c)

collect_asn_prefixes(v4, v6, ASNS)

resolved = []
for host in HOSTS:
    for addr in resolve_host(host):
        resolved.append(addr)
        try:
            ip = ipaddress.ip_address(addr)
        except ValueError:
            continue
        covered = False
        for c in list(v4) + list(v6):
            try:
                net = ipaddress.ip_network(c, strict=False)
            except ValueError:
                continue
            if ip.version == net.version and ip in net:
                covered = True
                break
        if covered:
            continue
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
