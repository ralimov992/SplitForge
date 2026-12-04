#!/usr/bin/env python3
"""Update fns.txt — FNS (Federal Tax Service) IPv4 ranges (DNS only).

No clean dedicated ASN: public frontends live on Rostelecom (AS12389) and
NGENIX CDN (AS34879). Pulling those ASNs would drag in unrelated networks.
DNS /32 only. GeoDNS / shared-CDN risk: dig outside RU and NGENIX IPs may
serve other sites on the same address.
"""
import ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "fns.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network, add_address, resolve_host

HOSTS = [
    "nalog.gov.ru", "www.nalog.gov.ru", "nalog.ru", "www.nalog.ru",
    "lkfl.nalog.ru", "lkfl2.nalog.ru", "lkul.nalog.ru", "lkip.nalog.ru",
    "lkip2.nalog.ru", "lknpd.nalog.ru", "egrul.nalog.ru", "service.nalog.ru",
    "npd.nalog.ru", "goskey.ru",
]
DNS_SERVERS = ["8.8.8.8", ""]


def resolve(host):
    return resolve_host(host, DNS_SERVERS)


v4 = set()
v6 = set()
for host in HOSTS:
    for addr in resolve(host):
        add_address(v4, v6, addr)

if not v4 and not v6:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

write_service_lists(OUT, v4, v6=v6)
