#!/usr/bin/env python3
"""Обновляет cloudflare.txt / cloudflare.v6.txt из www.cloudflare.com/ips-v4 и ips-v6"""
import urllib.request, ipaddress, os, sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "cloudflare.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network

v4 = set()
v6 = set()
UA = {"User-Agent": "Mozilla/5.0"}

# Official feed snapshot 2026-12-04 (www.cloudflare.com/ips-v4 + ips-v6).
# Used only when the matching family feed fails.
FALLBACK_V4 = [
    "103.21.244.0/22", "103.22.200.0/22", "103.31.4.0/22",
    "104.16.0.0/13", "104.24.0.0/14",
    "108.162.192.0/18", "131.0.72.0/22", "141.101.64.0/18",
    "162.158.0.0/15", "172.64.0.0/13",
    "173.245.48.0/20", "188.114.96.0/20", "190.93.240.0/20",
    "197.234.240.0/22", "198.41.128.0/17",
]
FALLBACK_V6 = [
    "2400:cb00::/32", "2606:4700::/32", "2803:f800::/32",
    "2405:b500::/32", "2405:8100::/32", "2a06:98c0::/29", "2c0f:f248::/32",
]


def fetch_lines(url):
    req = urllib.request.Request(url, headers=UA)
    return urllib.request.urlopen(req, timeout=15).read().decode()


v4_ok = False
try:
    for line in fetch_lines("https://www.cloudflare.com/ips-v4").strip().split("\n"):
        line = line.strip()
        if line:
            add_network(v4, v6, line)
            v4_ok = True
except Exception as e:
    print(f"Warning: Cloudflare ips-v4 feed failed: {e}", file=sys.stderr)

v6_ok = False
try:
    for line in fetch_lines("https://www.cloudflare.com/ips-v6").strip().split("\n"):
        line = line.strip()
        if line:
            add_network(v4, v6, line)
            v6_ok = True
except Exception as e:
    print(f"Warning: Cloudflare ips-v6 feed failed: {e}", file=sys.stderr)

if not v4_ok:
    print(
        "Warning: Cloudflare ips-v4 unreachable, using embedded fallback IPv4",
        file=sys.stderr,
    )
    for c in FALLBACK_V4:
        add_network(v4, v6, c)

if not v6_ok:
    print(
        "Warning: Cloudflare ips-v6 unreachable, using embedded fallback IPv6",
        file=sys.stderr,
    )
    for c in FALLBACK_V6:
        add_network(v4, v6, c)

write_service_lists(OUT, v4, v6=v6)
