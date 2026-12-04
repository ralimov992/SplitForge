#!/usr/bin/env python3
"""Update max.txt — MAX messenger IP ranges (dedicated VK prefix + DNS).

MAX runs on VK Company networks (AS47764). Public reporting and BGP show a
dedicated /20 for MAX (155.212.192.0/20). Mail.ru / OK.ru share broader VK
ASNs — do not dump the full VK set here (select "vk" for that).

Script seeds the dedicated /20, resolves max.ru / oneme.ru hosts, and adds
RIPEstat covering prefixes (capped at /20) only for addresses outside the
known block.
"""
import json, urllib.request, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "max.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network, add_address, resolve_host

# Dedicated MAX allocation inside AS47764 (4096 addresses)
KNOWN = [
    "155.212.192.0/20",
]

HOSTS = [
    "max.ru",
    "www.max.ru",
    "web.max.ru",
    "download.max.ru",
    "i.max.ru",
    "help.max.ru",
    "i.oneme.ru",
    "api.oneme.ru",
    "web.oneme.ru",
    "api-gost.oneme.ru",
    "download.cdn.oneme.ru",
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
for c in KNOWN:
    add_network(v4, v6, c)

resolved = []
for host in HOSTS:
    for addr in resolve(host):
        resolved.append(addr)
        try:
            ip = ipaddress.ip_address(addr)
            if any(
                ip.version == ipaddress.ip_network(c, strict=False).version
                and ip in ipaddress.ip_network(c, strict=False)
                for c in KNOWN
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
