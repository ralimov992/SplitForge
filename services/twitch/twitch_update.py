#!/usr/bin/env python3
"""Обновляет twitch.json — Twitch IP ranges (Fastly CDN + AWS + CloudFront)"""
import json, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_JSON = os.path.join(SCRIPT_DIR, "twitch.json")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_JSON
DNS = "8.8.8.8"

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