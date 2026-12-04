#!/usr/bin/env python3
"""Обновляет telegram.txt / telegram.v6.txt — cidr.txt + RIPEstat ASN + DNS"""
import json, urllib.request, ipaddress, os, sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "telegram.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_address, resolve_host

CIDR_URL = "https://core.telegram.org/resources/cidr.txt"
# AS211157 added 2026-12-04 (Telegram-AS, same org; covers 91.105.192.0/23 + 185.76.151.0/24)
ASNS = ["AS62041", "AS59930", "AS44907", "AS211157"]
HOSTS = ["web.telegram.org", "webk.telegram.org", "webz.telegram.org"]

# Snapshot of core.telegram.org/resources/cidr.txt (verified 2026-12-04).
# Always merged so RU blocks of the primary URL still leave a full baseline.
FALLBACK = [
    "91.108.4.0/22", "91.108.8.0/22", "91.108.12.0/22", "91.108.16.0/22",
    "91.108.20.0/22", "91.108.56.0/22", "149.154.160.0/20",
    "91.105.192.0/23", "185.76.151.0/24",
    "2001:b28:f23d::/48", "2001:b28:f23f::/48", "2001:67c:4e8::/48",
    "2001:b28:f23c::/48", "2a0a:f280::/32",
]

v4_nets = set()
v6_nets = set()

primary_ok = False
try:
    d = urllib.request.urlopen(CIDR_URL, timeout=15).read().decode()
    for line in d.splitlines():
        line = line.strip()
        try:
            net = ipaddress.ip_network(line, strict=False)
            if net.version == 4:
                v4_nets.add(net)
            else:
                v6_nets.add(net)
            primary_ok = True
        except ValueError:
            pass
except Exception as e:
    print(f"Warning: Telegram cidr.txt failed: {e}", file=sys.stderr)

ripe_ok = False
for asn in ASNS:
    try:
        data = json.loads(urllib.request.urlopen(
            f"https://stat.ripe.net/data/announced-prefixes/data.json?resource={asn}", timeout=30).read())
        for p in data.get("data", {}).get("prefixes", []):
            try:
                net = ipaddress.ip_network(p["prefix"], strict=False)
                if net.version == 4:
                    v4_nets.add(net)
                else:
                    v6_nets.add(net)
                ripe_ok = True
            except (ValueError, KeyError):
                pass
    except Exception as e:
        print(f"Warning: RIPEstat {asn} failed: {e}", file=sys.stderr)

if not primary_ok and not ripe_ok:
    print(
        "Warning: both cidr.txt and RIPEstat unreachable, using embedded fallback only",
        file=sys.stderr,
    )

for line in FALLBACK:
    net = ipaddress.ip_network(line, strict=False)
    if net.version == 4:
        v4_nets.add(net)
    else:
        v6_nets.add(net)

covered = list(v4_nets) + list(v6_nets)
v4 = {str(n) for n in v4_nets}
v6 = {str(n) for n in v6_nets}
for host in HOSTS:
    for addr in resolve_host(host):
        add_address(v4, v6, addr, covered=covered)

v4_agg = [str(c) for c in ipaddress.collapse_addresses(ipaddress.ip_network(x) for x in v4)]
v6_agg = [str(c) for c in ipaddress.collapse_addresses(ipaddress.ip_network(x) for x in v6)]

write_service_lists(OUT, v4_agg, v6=v6_agg)
