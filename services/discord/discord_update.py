#!/usr/bin/env python3
"""Обновляет discord.json — Discord IP ranges (Cloudflare CDN + DNS)"""
import json, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_JSON = os.path.join(SCRIPT_DIR, "discord.json")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_JSON
DNS = "8.8.8.8"

KNOWN_RANGES = [
    # Основной диапазон Discord (Cloudflare)
    "162.159.128.0/17",
]

HOSTS = [
    "discord.com",
    "gateway.discord.gg",
    "cdn.discordapp.com",
    "images-ext-1.discordapp.net",
    "media.discordapp.net",
    "attachments.discordapp.net",
    "status.discord.com",
    "updates.discord.com",
    "support.discord.com",
    "cdn.discord.com",
]

v4 = set()
for c in KNOWN_RANGES:
    try:
        v4.add(str(ipaddress.ip_network(c, strict=False)))
    except ValueError:
        pass

for host in HOSTS:
    try:
        r = subprocess.run(["dig", "+short", host, f"@{DNS}"], capture_output=True, text=True, timeout=10)
        for line in r.stdout.strip().split("\n"):
            line = line.strip().rstrip(".")
            try:
                addr = ipaddress.ip_address(line)
                if addr.version == 4 and not any(
                    addr in ipaddress.ip_network(c, strict=False) for c in KNOWN_RANGES
                ):
                    v4.add(f"{addr}/32")
            except ValueError:
                pass
    except Exception:
        pass

entries = [{"hostname": c, "ip": "", "ips": []} for c in sorted(v4, key=lambda x: ipaddress.ip_network(x))]

with open(OUT, "w") as f:
    json.dump(entries, f, indent=2, ensure_ascii=False)

print(f"Updated {OUT}: {len(entries)} IPv4 ranges")