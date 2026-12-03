#!/usr/bin/env python3
"""Update mts.txt — MTS CDN/cloud IPv4 ranges (RIPEstat ASN + DNS).

Uses AS60490 (MTS-CLOUD / MTS PJSC) — operator cloud and content delivery ASN
(AS-CLOUDMTS). Brand sites often sit on third-party CDN (e.g. ServicePipe
AS51115); those land as DNS /32 only, the third-party ASN is not pulled.

Excludes AS8359 (main MTS backbone, ~2M addresses of mixed last-mile/transit)
and AS25513 (MGTS Moscow residential telephone). No separable CDN ASN exists
inside AS8359.
"""
import json, urllib.request, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "mts.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network, add_address, resolve_host

ASNS = ["AS60490"]
HOSTS = [
    "mts.ru", "www.mts.ru", "static.mts.ru", "cloud.mts.ru", "lk.mts.ru",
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
