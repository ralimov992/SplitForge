#!/usr/bin/env python3
"""Update wildberries.txt — Wildberries / WB IPv4 ranges (RIPEstat ASN + DNS).

Covers LLC Wildberries ASNs: AS57073 (main), AS201512 (company CDN),
AS213105 (eApteka), plus regional AS201513 (KZ), AS211517 (GE), AS215070 (BY).
AS49053 (WB-TECH) announces 0 prefixes (RIPEstat 2026-12-05) — dropped.
Wholesale third-party CDNs (ServicePipe, Cloudflare, etc.) are not pulled;
brand hosts outside these ASNs are added as DNS /32.
"""
import json, urllib.request, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "wildberries.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network, add_address, resolve_host

ASNS = [
    "AS57073", "AS201512", "AS213105",
    "AS201513", "AS211517", "AS215070",
]
HOSTS = [
    "wildberries.ru", "www.wildberries.ru", "global.wildberries.ru",
    "seller.wildberries.ru", "wb.ru", "www.wb.ru",
    "eapteka.ru", "www.eapteka.ru",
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
