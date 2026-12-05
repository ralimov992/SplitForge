#!/usr/bin/env python3
"""Update cursor.txt — Cursor IDE inbound edges (DNS + covering ≤ /20).

Enterprise network docs publish domain patterns / host allowlists, not a
client inbound CIDR JSON:
https://cursor.com/docs/enterprise/network-configuration
Verified 2026-12-05 (#69 / #43). Docs explicitly prefer domain allowlisting
because IPs change (AWS ALB / Global Accelerator).

`cursor.com/docs/ips.json` is Cloud Agents / gitEgressProxy **egress** — not
used for split-tunnel inbound (same class as Discord/OpenAI egress feeds).

HOSTS expands the documented granular list (api*/gcpp/api5 agent NAL, auth,
CDN, dashboard, sign-in). Wildcards become KNOWN hosts, not a Cloudflare/AWS
dump. Shared S3 / Azure blob endpoints rotate across broad parents (> /20) and
are omitted — downloads already via `downloads.cursor.com` / CDN.

Covering ≤ /20 for foreign CDN / GA edges; AWS ALB parents typically
/11–/14 → covering drops → `/32` (short list expected, not data loss).

HOSTS is imported by grok_update.py so the Grok checkbox also covers Cursor.
"""
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "cursor.txt")

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import (
    write_service_lists,
    add_address,
    add_network,
    resolve_host,
    covering_prefix,
)

# Documented hosts from enterprise network-configuration (granular list +
# dashboard / sign-in). NXDOMAIN entries stay listed so CI picks them up when
# Cursor reactivates regional endpoints.
HOSTS = [
    # Core API / Tab / search
    "api2.cursor.sh",
    "api3.cursor.sh",
    "api4.cursor.sh",
    "api5.cursor.sh",
    "repo42.cursor.sh",
    "us-asia.gcpp.cursor.sh",
    "us-eu.gcpp.cursor.sh",
    "us-only.gcpp.cursor.sh",
    # *.api5.cursor.sh (official NAL / agent hosts)
    "agent.api5.cursor.sh",
    "agentn.api5.cursor.sh",
    "agent.us.api5.cursor.sh",
    "agentn.us.api5.cursor.sh",
    "agent.global.api5.cursor.sh",
    "agentn.global.api5.cursor.sh",
    # Auth / SSO
    "authenticate.cursor.sh",
    "authenticator.cursor.sh",
    "authentication.cursor.sh",
    "prod.authentication.cursor.sh",
    "adminportal42.cursor.sh",
    "accounts.spacexsi.com",
    "accounts.x.ai",
    # CDN / marketplace / downloads
    "marketplace.cursorapi.com",
    "cursor-cdn.com",
    "downloads.cursor.com",
    # Web dashboard (cursor.com / *.cursor.com)
    "cursor.com",
    "www.cursor.com",
]


def main(out=None):
    out = out or (sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT)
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

    write_service_lists(out, v4, v6=v6)


if __name__ == "__main__":
    main()
