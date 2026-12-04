#!/usr/bin/env python3
"""Обновляет digitalocean.txt — DigitalOcean IP ranges (RIPEstat + DNS).

AS14061 main; AS393406 (DigitalOcean) and AS46652 (ServerStack / DO)
added 2026-12-04 — same company.
"""
import json, urllib.request, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "digitalocean.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network, add_address, resolve_host

ASNS = ["AS14061", "AS393406", "AS46652"]
HOSTS = ["www.digitalocean.com", "cloud.digitalocean.com", "status.digitalocean.com", "api.digitalocean.com"]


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
    except Exception as e:
        print(
            f"Warning: DigitalOcean RIPEstat {asn} failed ({e})",
            file=sys.stderr,
        )

for host in HOSTS:
    for addr in resolve_host(host):
        add_address(v4, v6, addr, covered=list(v4) + list(v6))

if not v4 and not v6:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

write_service_lists(OUT, v4, v6=v6)
