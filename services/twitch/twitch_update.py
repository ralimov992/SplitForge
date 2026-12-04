#!/usr/bin/env python3
"""Update twitch.txt — Twitch IP ranges (DNS + covering ≤ /20).

2026-12-04 (#48): removed Fastly /16–/17, AWS /16, and CloudFront /16 static
dumps (foreign CDN wider than /20).

2026-12-04 (#47): AS46489 (TWITCH - Twitch Interactive Inc.) still exists in
ARIN/RIPEstat, but announced-prefixes is empty (0 routes). Historical Twitch
space is reassigned under Amazon; live UI/API/video edges resolve to Fastly or
CloudFront. Do not BGP-dump AS46489 until RIPEstat shows announcements again.
"""
import os, sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "twitch.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network, add_address, resolve_host, covering_prefix

HOSTS = [
    "twitch.tv",
    "www.twitch.tv",
    "irc.chat.twitch.tv",
    "pubsub-edge.twitch.tv",
    "api.twitch.tv",
    "gql.twitch.tv",
    "static.twitchcdn.net",
    "usher.ttvnw.net",
    "ext-twitch.tv",
]

v4 = set()
v6 = set()
resolved = []
for host in HOSTS:
    for addr in resolve_host(host):
        resolved.append(addr)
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
