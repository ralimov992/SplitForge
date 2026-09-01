#!/usr/bin/env python3
"""Обновляет twitch.txt — Twitch IP ranges (Fastly CDN + AWS + CloudFront)"""
import json, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "twitch.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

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