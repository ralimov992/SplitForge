#!/usr/bin/env python3
"""Update max.txt / max.v6.txt — MAX messenger ranges (DNS + covering RIPEstat prefixes).

MAX runs on VK Company networks (AS47764). Mail.ru / OK.ru share the same
company ASNs — do not add separate Mail/OK services. This script prefers
covering prefixes for resolved max.ru / oneme.ru hosts over dumping the full
VK ASN set (select "vk" for that).
"""
import json, urllib.request, ipaddress, os, sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "max.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_address, resolve_host

HOSTS = [
    "max.ru", "www.max.ru", "web.max.ru", "download.max.ru",
    "i.max.ru", "help.max.ru",
    "i.oneme.ru", "api.oneme.ru", "web.oneme.ru",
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
            net = ipaddress.ip_network(prefix, strict=False)
            if net.version == 4:
                v4.add(str(net))
            else:
                v6.add(str(net))
        else:
            add_address(v4, v6, addr)

covered = list(v4) + list(v6)
for addr in resolved:
    add_address(v4, v6, addr, covered=covered)

if not v4 and not v6:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

write_service_lists(OUT, v4, v6=v6)
