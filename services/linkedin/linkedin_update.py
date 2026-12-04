#!/usr/bin/env python3
"""Обновляет linkedin.txt — LinkedIn IP ranges (AS14413 + DNS covering).

2026-12-04 audit: removed GCP 130.211.0.0/16 and Cloudflare/Fastly /13–/16
static dumps (foreign CDN wider than /20). Use LinkedIn AS14413 BGP + DNS
covering prefixes ≤ /20.
"""
import json, urllib.request, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "linkedin.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network, add_address, resolve_host, covering_prefix

ASNS = ["AS14413"]
DNS_HOSTS = [
    "linkedin.com", "www.linkedin.com",
    "api.linkedin.com", "static.licdn.com",
    "media.licdn.com", "platform.linkedin.com",
    "learn.linkedin.com", "snap.licdn.com",
]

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
        print(f"Warning: RIPEstat {asn} failed: {e}", file=sys.stderr)

resolved = []
for host in DNS_HOSTS:
    for addr in resolve_host(host):
        resolved.append(addr)
        try:
            ip = ipaddress.ip_address(addr)
        except ValueError:
            continue
        covered = False
        for c in list(v4) + list(v6):
            try:
                net = ipaddress.ip_network(c, strict=False)
            except ValueError:
                continue
            if ip.version == net.version and ip in net:
                covered = True
                break
        if covered:
            continue
        prefix = covering_prefix(addr)
        if prefix:
            add_network(v4, v6, prefix)
        else:
            add_address(v4, v6, addr)

covered = list(v4) + list(v6)
for addr in resolved:
    add_address(v4, v6, addr, covered=covered)

if not v4 and not v6:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

write_service_lists(OUT, v4, v6=v6)
