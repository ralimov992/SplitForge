#!/usr/bin/env python3
"""Update vk.txt — VK / VKontakte IPv4 ranges (RIPEstat ASN + DNS).

Mail.ru and OK.ru share these VK Company nets — do not add separate Mail/OK
services that would duplicate the same ASNs.
"""
import json, urllib.request, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "vk.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network, add_address, resolve_host

ASNS = [
    "AS47764",  # VK-AS (Mail.Ru / VK Company core)
    "AS47541",  # VKONTAKTE-SPB-AS
    "AS47542",  # VKONTAKTE-MSK-CDN-AS
    "AS28709",  # VKONTAKTE-REGIONAL-CDN
]
HOSTS = [
    "vk.com", "www.vk.com", "m.vk.com", "api.vk.com",
    "login.vk.com", "id.vk.com",
]
DNS_SERVERS = ["8.8.8.8", ""]


def resolve(host):
    return resolve_host(host, DNS_SERVERS)


v4 = set()
v6 = set()
for asn in ASNS:
    try:
        data = json.loads(urllib.request.urlopen(
            f"https://stat.ripe.net/data/announced-prefixes/data.json?resource={asn}", timeout=30).read())
        for p in data.get("data", {}).get("prefixes", []):
            try:
                net = ipaddress.ip_network(p["prefix"], strict=False)
                if net.version == 4:
                    v4.add(str(net))
                else:
                    v6.add(str(net))
            except (ValueError, KeyError):
                pass
    except Exception:
        pass

covered = list(v4) + list(v6)
for host in HOSTS:
    for addr in resolve(host):
        add_address(v4, v6, addr, covered=covered)

if not v4 and not v6:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

write_service_lists(OUT, v4, v6=v6)
