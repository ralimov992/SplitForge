#!/usr/bin/env python3
"""Update gosuslugi.txt — Gosuslugi / ESIA IPv4 ranges (RIPEstat ASN + DNS).

AS196747 (Electronic-government) is the dedicated ASN. Main portal / ESIA
frontends also sit behind Rostelecom GSLB (AS12389); those land as /32 from DNS.
GeoDNS risk: dig from outside RU may miss some regional endpoints.
"""
import os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "gosuslugi.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, collect_asn_prefixes, add_network, add_address, resolve_host

ASNS = ["AS196747"]
HOSTS = [
    "gosuslugi.ru", "www.gosuslugi.ru", "esia.gosuslugi.ru",
    "lk.gosuslugi.ru", "pos.gosuslugi.ru", "static.gosuslugi.ru",
    "gu-st.ru",
]
DNS_SERVERS = ["8.8.8.8", ""]


def resolve(host):
    return resolve_host(host, DNS_SERVERS)


v4 = set()
v6 = set()
collect_asn_prefixes(v4, v6, ASNS)

covered = list(v4) + list(v6)
for host in HOSTS:
    for addr in resolve(host):
        add_address(v4, v6, addr, covered=covered)

if not v4 and not v6:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

write_service_lists(OUT, v4, v6=v6)
