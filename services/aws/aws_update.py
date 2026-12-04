#!/usr/bin/env python3
"""Обновляет aws.txt / aws.v6.txt из ip-ranges.amazonaws.com/ip-ranges.json"""
import json, urllib.request, ipaddress, os, sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "aws.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists

data = json.loads(urllib.request.urlopen("https://ip-ranges.amazonaws.com/ip-ranges.json", timeout=30).read())

v4 = set()
v6 = set()
for entry in data.get("prefixes", []):
    try:
        net = ipaddress.ip_network(entry["ip_prefix"], strict=False)
        if net.version == 4:
            v4.add(str(net))
    except (ValueError, KeyError):
        pass
for entry in data.get("ipv6_prefixes", []):
    try:
        net = ipaddress.ip_network(entry["ipv6_prefix"], strict=False)
        if net.version == 6:
            v6.add(str(net))
    except (ValueError, KeyError):
        pass

# Merge adjacent/overlapping prefixes: same coverage, fewer lines
v4 = [str(n) for n in ipaddress.collapse_addresses(ipaddress.ip_network(x) for x in v4)]
v6 = [str(n) for n in ipaddress.collapse_addresses(ipaddress.ip_network(x) for x in v6)]

write_service_lists(OUT, v4, v6=v6)
