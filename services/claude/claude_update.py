#!/usr/bin/env python3
"""Update claude.txt — Anthropic / Claude IPv4 ranges (official docs + DNS).

Official source: https://platform.claude.com/docs/en/api/ip-addresses
Inbound (client → Anthropic): 160.79.104.0/23, 153.61.224.0/22
Outbound (Anthropic → MCP/tools): 160.79.104.0/21, 153.61.208.0/20

AS399358 announces the inbound /23. DNS extras only when outside known ranges.
Do not include phased-out GCP /32s from the docs.
"""
import ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "claude.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

# From Anthropic platform docs (inbound + outbound IPv4)
KNOWN = [
    "160.79.104.0/23",   # inbound
    "153.61.224.0/22",   # inbound
    "160.79.104.0/21",   # outbound (covers inbound /23)
    "153.61.208.0/20",   # outbound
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
    for server in DNS_SERVERS:
        cmd = ["dig", "+short", "+time=2", "+tries=1", host]
        if server:
            cmd.append(f"@{server}")
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=8)
            addrs = [l.strip().rstrip(".") for l in r.stdout.split("\n")]
            v4 = [a for a in addrs if a.count(".") == 3 and ":" not in a]
            if v4:
                return v4
        except Exception:
            pass
    return []


v4 = set()
for c in KNOWN:
    try:
        v4.add(str(ipaddress.ip_network(c, strict=False)))
    except ValueError:
        pass

covered = list(v4)
for host in HOSTS:
    for addr in resolve(host):
        try:
            ip = ipaddress.ip_address(addr)
            if ip.version != 4:
                continue
            if not any(ip in ipaddress.ip_network(c, strict=False) for c in covered):
                v4.add(f"{addr}/32")
        except ValueError:
            pass

if not v4:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

with open(OUT, "w") as f:
    f.write("\n".join(sorted(v4, key=lambda x: ipaddress.ip_network(x))) + "\n")

print(f"Updated {OUT}: {len(v4)} IPv4 ranges")
