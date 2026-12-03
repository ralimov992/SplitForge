#!/usr/bin/env python3
"""Обновляет discord.txt — Discord IP ranges (Cloudflare CDN + DNS)"""
import json, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "discord.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network, add_address, resolve_host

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
v6 = set()
for c in KNOWN_RANGES:
    add_network(v4, v6, c)

for host in HOSTS:
    for addr in resolve_host(host):
        add_address(v4, v6, addr, covered=KNOWN_RANGES)

if not v4 and not v6:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

write_service_lists(OUT, v4, v6=v6)
