#!/usr/bin/env python3
"""Update sovcombank.txt — Sovcombank IPv4 ranges (RIPEstat ASN + DNS).

Uses PJSC Sovcombank / Sovkombank ASNs that still announce under
ORG-LI20-RIPE: AS197258 (primary), AS209973, AS51136 (HCFBank).
Silent registrations removed 2026-12-05 (0 RIPEstat announced-prefixes):
AS199463, AS34155, AS34336, AS43600, AS44165, AS49241.
Shared CDN/WAF ASNs are not pulled.
"""
import json, urllib.request, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "sovcombank.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network, add_address, resolve_host

ASNS = [
    "AS197258", "AS209973", "AS51136",
]
HOSTS = [
    "sovcombank.ru", "www.sovcombank.ru",
    "sovcom.ru", "www.sovcom.ru",
    "halvacard.ru", "www.halvacard.ru",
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
