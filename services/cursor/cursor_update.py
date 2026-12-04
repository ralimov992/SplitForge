#!/usr/bin/env python3
"""Update cursor.txt — Cursor IDE / Grok Build API and CDN ranges (DNS).

Source domains from Cursor network allowlisting docs and enterprise feedback:
https://cursor.com/docs/enterprise/network-configuration
Docs publish domain patterns, not a CIDR JSON — HOSTS is a DNS allowlist
(verified against docs 2026-12-04). Broader host coverage → issue #43.

Wildcards *.api5.cursor.sh and *.authentication.cursor.sh are expanded to the
documented host list (agent/agentn + regional variants; prod.authentication).
No wholesale Cloudflare/AWS dump.

HOSTS is imported by grok_update.py so the Grok checkbox also covers Cursor.
"""
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "cursor.txt")

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_address, resolve_host

# Exact hosts from the user request + documented wildcard expansions.
# Docs also list api5/gcpp/authenticate/authentication/accounts.* — deferred to #43.
HOSTS = [
    # Core API / CDN
    "api2.cursor.sh",
    "api3.cursor.sh",
    "api4.cursor.sh",
    "repo42.cursor.sh",
    "authenticator.cursor.sh",
    "marketplace.cursorapi.com",
    "cursor-cdn.com",
    "downloads.cursor.com",
    # *.api5.cursor.sh (official NAL / agent hosts)
    "agent.api5.cursor.sh",
    "agentn.api5.cursor.sh",
    "agent.us.api5.cursor.sh",
    "agentn.us.api5.cursor.sh",
    "agent.global.api5.cursor.sh",
    "agentn.global.api5.cursor.sh",
    # *.authentication.cursor.sh
    "prod.authentication.cursor.sh",
]


def main(out=None):
    out = out or (sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT)
    v4 = set()
    v6 = set()
    for host in HOSTS:
        for addr in resolve_host(host):
            add_address(v4, v6, addr)

    if not v4 and not v6:
        print("Error: no ranges collected, keeping existing data", file=sys.stderr)
        sys.exit(1)

    write_service_lists(out, v4, v6=v6)


if __name__ == "__main__":
    main()
