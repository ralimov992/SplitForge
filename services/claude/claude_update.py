#!/usr/bin/env python3
"""Обновляет claude.json — Anthropic (Claude) IP ranges"""
import json, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_JSON = os.path.join(SCRIPT_DIR, "claude.json")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_JSON

# Anthropic ASN 160.79 — выделенный диапазон
# Основной трафик проходит через AWS, эти диапазоны в aws.json
KNOWN = ["160.79.0.0/16", "160.111.0.0/16"]

HOSTS = ["claude.ai", "api.anthropic.com", "console.anthropic.com"]

DNS_SERVER = "8.8.8.8"

v4 = set()
for c in KNOWN:
    try:
        v4.add(str(ipaddress.ip_network(c, strict=False)))
    except ValueError:
        pass

for host in HOSTS:
    try:
        r = subprocess.run(["dig", "+short", host, f"@{DNS_SERVER}"], capture_output=True, text=True, timeout=10)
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