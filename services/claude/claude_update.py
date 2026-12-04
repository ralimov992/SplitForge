#!/usr/bin/env python3
"""Update claude.txt — Anthropic / Claude IP ranges (official docs + DNS).

Official source: https://platform.claude.com/docs/en/api/ip-addresses
Docs are not scraped — ranges are copied into KNOWN (verified 2026-12-04).
Inbound IPv4: 160.79.104.0/23, 153.61.224.0/22
Inbound IPv6: 2607:6bc0::/48
Outbound IPv4: 160.79.104.0/21, 153.61.208.0/20

AS399358 announces the inbound /23. DNS extras only when outside known ranges.
Do not include phased-out GCP /32s from the docs.
"""
import ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "claude.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network, add_address, resolve_host

# From Anthropic platform docs (inbound + outbound); last verified 2026-12-04
KNOWN = [
    "160.79.104.0/23",   # inbound IPv4
    "153.61.224.0/22",   # inbound IPv4
    "2607:6bc0::/48",    # inbound IPv6
    "160.79.104.0/21",   # outbound IPv4 (covers inbound /23)
    "153.61.208.0/20",   # outbound IPv4
]

HOSTS = [
    "claude.ai",
    "www.anthropic.com",
    "anthropic.com",
    "api.anthropic.com",
    "console.anthropic.com",
    "docs.anthropic.com",
]
DNS_SERVERS = ["8.8.8.8", ""]


def resolve(host):
    return resolve_host(host, DNS_SERVERS)


v4 = set()
v6 = set()
for c in KNOWN:
    add_network(v4, v6, c)

covered = list(v4) + list(v6)
for host in HOSTS:
    for addr in resolve(host):
        add_address(v4, v6, addr, covered=covered)

if not v4 and not v6:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

write_service_lists(OUT, v4, v6=v6)
