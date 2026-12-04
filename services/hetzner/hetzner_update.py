#!/usr/bin/env python3
"""Обновляет hetzner.txt — Hetzner IP диапазоны (AS24940)"""
import json, urllib.request, ipaddress, os, sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "hetzner.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network, add_address, resolve_host

# Источник: RIPE stat — BGP-анонсированные префиксы AS24940 (Hetzner Online GmbH)
url = "https://stat.ripe.net/data/announced-prefixes/data.json?resource=AS24940"
data = json.loads(urllib.request.urlopen(url, timeout=20).read())

v4 = set()
v6 = set()
for p in data.get("data", {}).get("prefixes", []):
    try:
        net = ipaddress.ip_network(p["prefix"], strict=False)
        if net.version == 4:
            v4.add(str(net))
        else:
            v6.add(str(net))
    except (ValueError, KeyError):
        pass

if not v4 and not v6:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

write_service_lists(OUT, v4, v6=v6)
