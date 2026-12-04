#!/usr/bin/env python3
"""Обновляет gcp.txt / gcp.v6.txt — Google Cloud IP ranges"""
import json, urllib.request, ipaddress, os, sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "gcp.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists

# Google Cloud публикует свои диапазоны через JSON endpoint
# Источник: https://www.gstatic.com/ipranges/cloud.json
data = json.loads(urllib.request.urlopen("https://www.gstatic.com/ipranges/cloud.json", timeout=15).read())

v4 = set()
v6 = set()
for entry in data.get("prefixes", []):
    p4 = entry.get("ipv4Prefix")
    p6 = entry.get("ipv6Prefix")
    if p4:
        try:
            net = ipaddress.ip_network(p4, strict=False)
            if net.version == 4:
                v4.add(str(net))
        except ValueError:
            pass
    if p6:
        try:
            net = ipaddress.ip_network(p6, strict=False)
            if net.version == 6:
                v6.add(str(net))
        except ValueError:
            pass

# Merge adjacent/overlapping prefixes: same coverage, fewer lines
v4 = [str(n) for n in ipaddress.collapse_addresses(ipaddress.ip_network(x) for x in v4)]
v6 = [str(n) for n in ipaddress.collapse_addresses(ipaddress.ip_network(x) for x in v6)]

write_service_lists(OUT, v4, v6=v6)
