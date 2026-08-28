#!/usr/bin/env python3
"""Обновляет hetzner-platform.json — Hetzner Cloud Platform (console, API)"""
import json, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_JSON = os.path.join(SCRIPT_DIR, "hetzner_platform.json")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_JSON
DNS = "8.8.8.8"

HOSTS = [
    "hetzner.com",
    "console.hetzner.com",
    "cloud.hetzner.com",
    "robot.hetzner.com",
    "api.hetzner.cloud",
    "dns.hetzner.com",
    "docs.hetzner.com",
    "accounts.hetzner.com",
    "auth.hetzner.com",
    "status.hetzner.com",
    "support.hetzner.com",
]

v4 = set()
for host in HOSTS:
    try:
        r = subprocess.run(["dig", "+short", host, f"@{DNS}"], capture_output=True, text=True, timeout=10)
        for line in r.stdout.strip().split("\n"):
            line = line.strip().rstrip(".")
            try:
                addr = ipaddress.ip_address(line)
                if addr.version == 4:
                    v4.add(f"{addr}/32")
            except ValueError:
                pass
    except Exception:
        pass

entries = [{"hostname": c, "ip": "", "ips": []} for c in sorted(v4, key=lambda x: ipaddress.ip_network(x))]

with open(OUT, "w") as f:
    json.dump(entries, f, indent=2, ensure_ascii=False)

print(f"Updated {OUT}: {len(entries)} IPv4 ranges")