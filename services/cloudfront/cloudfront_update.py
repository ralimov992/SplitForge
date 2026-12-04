#!/usr/bin/env python3
"""Update cloudfront.txt / cloudfront.v6.txt from AWS ip-ranges CLOUDFRONT."""
import json
import os
import sys
import urllib.request

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "cloudfront.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network

URL = "https://ip-ranges.amazonaws.com/ip-ranges.json"

v4 = set()
v6 = set()
try:
    data = json.loads(urllib.request.urlopen(URL, timeout=30).read())
except Exception as e:
    print(f"Error: AWS ip-ranges.json failed: {e}", file=sys.stderr)
    sys.exit(1)

for entry in data.get("prefixes") or []:
    if entry.get("service") != "CLOUDFRONT":
        continue
    add_network(v4, v6, entry.get("ip_prefix", ""))

for entry in data.get("ipv6_prefixes") or []:
    if entry.get("service") != "CLOUDFRONT":
        continue
    add_network(v4, v6, entry.get("ipv6_prefix", ""))

if not v4 and not v6:
    print("Error: no CLOUDFRONT ranges in AWS feed", file=sys.stderr)
    sys.exit(1)

write_service_lists(OUT, v4, v6=v6)
