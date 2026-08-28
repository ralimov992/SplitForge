#!/usr/bin/env python3
"""Обновляет openai.json — OpenAI/ChatGPT IP ranges (Cloudflare-hosted)"""
import json, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_JSON = os.path.join(SCRIPT_DIR, "openai.json")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_JSON

HOSTS = ["chat.openai.com", "api.openai.com", "openai.com", "auth0.openai.com"]

DNS_SERVER = "8.8.8.8"

v4 = set()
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