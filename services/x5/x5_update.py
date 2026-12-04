#!/usr/bin/env python3
"""Update x5.txt — X5 Retail Group IPv4 ranges (RIPEstat ASN + DNS).

Covers holding AS44704 (X5-RETAIL-GROUP-AS / Perekrestok-2000 LLC) used by
Pyaterochka, Perekrestok (ex-Karusel), Chizhik and related brands.
AS198027 (X5-AS / PJSC X5 Corporate Center) is IPv6-only today — listed for
completeness; IPv4 collection ignores it. Shared CDN ASNs (e.g. ServicePipe)
are not pulled; brand sites on CDN land as DNS /32.
"""
import json, urllib.request, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "x5.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network, add_address, resolve_host

ASNS = ["AS44704", "AS198027"]
HOSTS = [
    "x5.ru", "www.x5.ru", "lk.x5.ru", "api.x5.ru", "media.x5.ru",
    "5ka.ru", "www.5ka.ru",
    "pyaterochka.ru", "www.pyaterochka.ru",
    "perekrestok.ru", "www.perekrestok.ru", "my.perekrestok.ru",
    "chizhik.club", "www.chizhik.club",
    "okolo.market", "okolo.app",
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
