#!/usr/bin/env python3
"""Update discord.txt — Discord IPv4 ranges (official feed + Cloudflare client + DNS).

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

OFFICIAL_URL = "https://cdn.discordapp.com/ipranges/discord.json"

# Cloudflare anycast used by Discord client / gateway / CDN hostnames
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
        cidr = p.get("ipv4Prefix")
        if not cidr:
            continue
        try:
            net = ipaddress.ip_network(cidr, strict=False)
            if net.version == 4:
                v4.add(str(net))
        except ValueError:
            pass
except Exception as e:
    print(f"Warning: official Discord feed failed: {e}", file=sys.stderr)

for c in KNOWN_CLIENT:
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
