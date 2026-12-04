#!/usr/bin/env python3
"""Update wink.txt — Wink streaming IP ranges (DNS + covering prefixes).

Wink (Rostelecom/NMG) has no dedicated ASN. Do not pull Rostelecom last-mile
AS12389 or shared ISP AS34879 wholesale. Prefer RIPEstat covering prefixes
(capped at /20) for wink.ru / more.tv brand hosts.
"""
import json, urllib.request, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "wink.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network, add_address, resolve_host

HOSTS = [
    "wink.ru", "www.wink.ru", "cdn.wink.ru", "player.wink.ru",
    "more.tv", "www.more.tv", "api.more.tv", "static.more.tv",
]
DNS_SERVERS = ["8.8.8.8", ""]


def resolve(host):
    return resolve_host(host, DNS_SERVERS)


def covering_prefix(addr):
    try:
        data = json.loads(urllib.request.urlopen(
            f"https://stat.ripe.net/data/network-info/data.json?resource={addr}", timeout=20).read())
        prefix = data.get("data", {}).get("prefix")
        if prefix:
            net = ipaddress.ip_network(prefix, strict=False)
            if net.version == 4 and net.prefixlen >= 20:
                return str(net)
            if net.version == 6 and net.prefixlen >= 32:
                return str(net)
    except Exception:
        pass
    return None


v4 = set()
v6 = set()
resolved = []
for host in HOSTS:
    for addr in resolve(host):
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
