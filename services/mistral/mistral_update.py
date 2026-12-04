#!/usr/bin/env python3
"""Update mistral.txt — Mistral AI inbound edges (DNS + covering ≤ /20).

AS212949 (MISTRALAI_HQ) and AS209952 (Mistral-Compute) announce HQ/compute
prefixes, but chat/api/codestral hosts resolve to Cloudflare (AS13335).
Published crawler IP lists are egress-only. Stay DNS covering; do not dump CF
or compute ASN for client split-tunnel. Verified 2026-12-04 (#47).
"""
import os, sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "mistral.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network, add_address, resolve_host, covering_prefix

HOSTS = [
    "mistral.ai",
    "www.mistral.ai",
    "api.mistral.ai",
    "chat.mistral.ai",
    "codestral.mistral.ai",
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
