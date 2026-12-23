#!/usr/bin/env python3
"""Update gazprombank.txt — Gazprombank IP ranges (own ASNs + covering).

Gazprombank-owned: AS35022, AS48033, AS51536. The public website currently
resolves into AS209030 (Kaspersky Lab / KDP) — shared protection edge.
Do NOT dump AS209030 wholesale. Prefer RIPEstat covering prefixes (capped
at /20) for brand hosts outside bank ASNs.
"""
import ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "gazprombank.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, collect_asn_prefixes, add_network, add_address, resolve_host, covering_prefix

ASNS = ["AS35022", "AS48033", "AS51536"]
HOSTS = [
    "gazprombank.ru", "www.gazprombank.ru", "gpb.ru", "www.gpb.ru",
    "ib.gazprombank.ru", "online.gazprombank.ru",
]
DNS_SERVERS = ["8.8.8.8", ""]


def resolve(host):
    return resolve_host(host, DNS_SERVERS)




v4 = set()
v6 = set()
collect_asn_prefixes(v4, v6, ASNS)

resolved = []
for host in HOSTS:
    for addr in resolve(host):
        resolved.append(addr)
        try:
            ip = ipaddress.ip_address(addr)
            covered_now = list(v4) + list(v6)
            if any(
                ip.version == ipaddress.ip_network(c, strict=False).version
                and ip in ipaddress.ip_network(c, strict=False)
                for c in covered_now
            ):
                continue
        except ValueError:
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
