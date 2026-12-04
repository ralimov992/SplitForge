#!/usr/bin/env python3
"""Update discord.txt — Discord IP ranges (official feed + Cloudflare client + DNS).

Official source: https://cdn.discordapp.com/ipranges/discord.json
(Discord documents this as egress for Discordbot / media / API).

Client traffic to discord.com / gateway is on Cloudflare (AS13335). We keep a
known Cloudflare client prefix and add DNS /32 only when outside known ranges.
Do not dump all of Cloudflare — mark the CDN limit in services/README.md.
"""
import json, urllib.request, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "discord.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network, add_address, resolve_host

OFFICIAL_URL = "https://cdn.discordapp.com/ipranges/discord.json"

# Cloudflare anycast used by Discord client / gateway / CDN hostnames
# (not in the egress JSON; verified still needed 2026-12-04)
KNOWN_CLIENT = [
    "162.159.128.0/17",
]

HOSTS = [
    "discord.com",
    "discordapp.com",
    "discord.gg",
    "discord.media",
    "gateway.discord.gg",
    "cdn.discordapp.com",
    "media.discordapp.net",
    "attachments.discordapp.net",
    "images-ext-1.discordapp.net",
    "status.discord.com",
    "updates.discord.com",
    "support.discord.com",
    "cdn.discord.com",
    "latency.discord.media",
]
DNS_SERVERS = ["8.8.8.8", ""]


def resolve(host):
    return resolve_host(host, DNS_SERVERS)


v4 = set()

v6 = set()
try:
    req = urllib.request.Request(
        OFFICIAL_URL,
        headers={
            "User-Agent": "SplitForge/1.0 (+https://github.com/ralimov992/SplitForge)",
            "Accept": "application/json",
        },
    )
    data = json.loads(urllib.request.urlopen(req, timeout=20).read())
    for p in data.get("prefixes", []):
        for key in ("ipv4Prefix", "ipv6Prefix"):
            cidr = p.get(key)
            if not cidr:
                continue
            try:
                net = ipaddress.ip_network(cidr, strict=False)
                if net.version == 4:
                    v4.add(str(net))
                else:
                    v6.add(str(net))
            except ValueError:
                pass
except Exception as e:
    print(f"Warning: official Discord feed failed: {e}", file=sys.stderr)

for c in KNOWN_CLIENT:
    add_network(v4, v6, c)

covered = list(v4) + list(v6)
for host in HOSTS:
    for addr in resolve(host):
        add_address(v4, v6, addr, covered=covered)

if not v4 and not v6:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

write_service_lists(OUT, v4, v6=v6)
