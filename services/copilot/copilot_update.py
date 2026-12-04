#!/usr/bin/env python3
"""Update copilot.txt — GitHub Copilot inbound edges (DNS + covering ≤ /20).

githubcopilot.com / api.githubcopilot.com sit on GitHub AS36459; the proxy host
is often Azure (AS8075). Do not dump all of AS36459 here — that is the `github`
service (meta.json L1 already merges Copilot DNS hosts). Stay DNS covering.
Verified 2026-12-04 (#47).
"""
import os, sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "copilot.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network, add_address, resolve_host, covering_prefix

HOSTS = [
    "githubcopilot.com",
    "api.githubcopilot.com",
    "copilot-proxy.githubusercontent.com",
    "copilot-telemetry.githubusercontent.com",
    "copilot.individual.githubcopilot.com",
    "copilot-proxy.individual.githubcopilot.com",
    "copilot-proxy.business.githubcopilot.com",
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
