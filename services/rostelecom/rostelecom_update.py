#!/usr/bin/env python3
"""Update rostelecom.txt — Rostelecom CDN/infra IPv4 ranges (RIPEstat ASN + DNS).

Includes AS8342 (RTCOMM-AS / JSC RTComm.RU hosting subsidiary) and AS34879
(CCT-AS / NGENIX content CDN; historically RT ecosystem, brand/CDN hosts).

Excludes AS12389 (ROSTELECOM-AS): ~3000+ prefixes / tens of millions of
addresses — inseparable last-mile + customer dump. Corporate/CDN hosts that
live only in AS12389 are added as DNS /32 when not covered by the ASNs above.
Also skips residential cable AS42610 (NCNET/Onlime) and regional last-mile ASNs.
"""
import json, urllib.request, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "rostelecom.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network, add_address, resolve_host

ASNS = ["AS8342", "AS34879"]
HOSTS = [
    "rt.ru", "www.rt.ru", "cdn.rt.ru", "lk.rt.ru",
    "ngenix.net", "www.ngenix.net",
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
