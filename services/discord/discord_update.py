#!/usr/bin/env python3
"""Обновляет discord.txt — Discord IP ranges (Cloudflare CDN + DNS)"""
import json, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "discord.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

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
        r = None
        for _srv in ("8.8.8.8", ""):
            _cmd = ["dig", "+short", "+time=2", "+tries=1", host] + ([f"@{_srv}"] if _srv else [])
            try:
                r = subprocess.run(_cmd, capture_output=True, text=True, timeout=5)
                if r.returncode == 0 and r.stdout.strip():
                    break
            except Exception:
                r = None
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

if not v4:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

with open(OUT, "w") as f:
    f.write("\n".join(sorted(v4, key=lambda x: ipaddress.ip_network(x))) + "\n")

print(f"Updated {OUT}: {len(v4)} IPv4 ranges")