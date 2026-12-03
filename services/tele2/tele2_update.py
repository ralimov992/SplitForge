#!/usr/bin/env python3
"""Update tele2.txt — t2 / Tele2 (T2 Mobile LLC) IPv4 ranges (RIPEstat ASN + DNS).

Uses all aut-num under ORG-MCC1-RIPE (T2 Mobile LLC): AS12958, AS15378,
AS34287, AS41330, AS41592, AS42437, AS48092, AS48190. Aggregate space is
modest (~0.3M addresses) — not a wholesale dump of RU internet — so the full
operator org set is included (regional mobile + content-adjacent peering).

Brand sites (t2.ru / tele2.ru) currently resolve on NGENIX (AS34879); those
IPs are added as DNS /32 here. Shared third-party CDN ASNs are not pulled.
"""
import json, urllib.request, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "tele2.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network, add_address, resolve_host

ASNS = [
    "AS12958", "AS15378", "AS34287", "AS41330",
    "AS41592", "AS42437", "AS48092", "AS48190",
]
HOSTS = [
    "t2.ru", "www.t2.ru", "tele2.ru", "www.tele2.ru",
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
