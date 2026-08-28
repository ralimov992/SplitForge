#!/usr/bin/env python3
"""Обновляет whatsapp.json — WhatsApp IP ranges (Meta infrastructure + DNS)"""
import json, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_JSON = os.path.join(SCRIPT_DIR, "whatsapp.json")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_JSON
DNS = "8.8.8.8"

# Meta/WhatsApp собственные диапазоны
KNOWN_RANGES = [
    # WhatsApp / Meta
    "31.13.64.0/18",
    "31.13.24.0/21",
    "157.240.0.0/16",
    "57.144.0.0/16",
    "69.63.176.0/20",
    "69.171.224.0/19",
    "66.220.144.0/20",
    "66.112.176.0/20",
    "103.4.96.0/22",
    "173.252.64.0/18",
    "173.252.192.0/18",
    "179.60.192.0/22",
    "179.60.196.0/22",
    "185.60.216.0/22",
    "185.188.28.0/22",
    "199.201.64.0/22",
    "204.15.20.0/22",
]

HOSTS = [
    "whatsapp.com",
    "web.whatsapp.com",
    "chat.cdn.whatsapp.net",
    "media-mxp1-1.cdn.whatsapp.net",
    "static.whatsapp.net",
    "pps.whatsapp.net",
    "wa.me",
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