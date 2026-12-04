#!/usr/bin/env python3
"""Update bunnycdn.txt / bunnycdn.v6.txt from bunny.net edge server IP lists."""
import json
import os
import sys
import urllib.request

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "bunnycdn.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_address

V4_URL = "https://bunnycdn.com/api/system/edgeserverlist"
V6_URL = "https://bunnycdn.com/api/system/edgeserverlist/IPv6"
UA = {"User-Agent": "SplitForge/1.0", "Accept": "application/json"}


def fetch_ips(url):
    req = urllib.request.Request(url, headers=UA)
    data = json.loads(urllib.request.urlopen(req, timeout=30).read())
    if not isinstance(data, list):
        raise ValueError(f"expected JSON array, got {type(data).__name__}")
    return [str(x).strip() for x in data if str(x).strip()]


v4 = set()
v6 = set()
v4_ok = False
v6_ok = False

try:
    for ip in fetch_ips(V4_URL):
        if add_address(v4, v6, ip):
            v4_ok = True
except Exception as e:
    print(f"Warning: BunnyCDN IPv4 edgeserverlist failed: {e}", file=sys.stderr)

try:
    for ip in fetch_ips(V6_URL):
        if add_address(v4, v6, ip):
            v6_ok = True
except Exception as e:
    print(f"Warning: BunnyCDN IPv6 edgeserverlist failed: {e}", file=sys.stderr)

if not v4_ok and not v6_ok:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

if not v4_ok:
    print("Warning: BunnyCDN IPv4 empty this run", file=sys.stderr)
if not v6_ok:
    print("Warning: BunnyCDN IPv6 empty this run", file=sys.stderr)

write_service_lists(OUT, v4, v6=v6)
