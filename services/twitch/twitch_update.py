#!/usr/bin/env python3
"""Обновляет twitch.txt — Twitch IP ranges (Fastly CDN + AWS + CloudFront)"""
import json, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "twitch.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network, add_address, resolve_host

KNOWN_RANGES = [
    # Fastly CDN (twitch.tv, h2.twitch.map.fastly.net, static.twitchcdn.net)
    "146.75.0.0/17",
    "151.101.0.0/16",
    # AWS us-west-2 (irc.chat.twitch.tv, pubsub-edge.twitch.tv)
    "34.210.0.0/16",
    "44.227.0.0/16",
    "44.236.0.0/16",
    # CloudFront (api.twitch.tv, usher.ttvnw.net, s.twitchcdn.net)
    "13.32.0.0/16",
    "13.33.0.0/16",
    "13.35.0.0/16",
    "18.160.0.0/16",
    "18.164.0.0/16",
    "18.165.0.0/16",
    "52.84.0.0/16",
    "52.85.0.0/16",
    # AWS Global Accelerator (video/twitch)
    "52.223.128.0/17",
]

HOSTS = [
    "twitch.tv",
    "www.twitch.tv",
    "irc.chat.twitch.tv",
    "pubsub-edge.twitch.tv",
    "api.twitch.tv",
    "static.twitchcdn.net",
    "usher.ttvnw.net",
    "ext-twitch.tv",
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
