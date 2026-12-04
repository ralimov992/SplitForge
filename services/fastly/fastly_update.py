#!/usr/bin/env python3
"""Update fastly.txt / fastly.v6.txt from api.fastly.com/public-ip-list."""
import json
import os
import sys
import urllib.request

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "fastly.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network

URL = "https://api.fastly.com/public-ip-list"
UA = {"User-Agent": "SplitForge/1.0", "Accept": "application/json"}

v4 = set()
v6 = set()
try:
    req = urllib.request.Request(URL, headers=UA)
    data = json.loads(urllib.request.urlopen(req, timeout=30).read())
except Exception as e:
    print(f"Error: Fastly public-ip-list failed: {e}", file=sys.stderr)
    sys.exit(1)

for cidr in data.get("addresses") or []:
    add_network(v4, v6, cidr)
for cidr in data.get("ipv6_addresses") or []:
    add_network(v4, v6, cidr)

if not v4 and not v6:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

write_service_lists(OUT, v4, v6=v6)
