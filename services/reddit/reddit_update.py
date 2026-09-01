#!/usr/bin/env python3
"""Обновляет reddit.json — Reddit IP ranges (Fastly-hosted)"""
import json, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_JSON = os.path.join(SCRIPT_DIR, "reddit.json")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_JSON

HOSTS = ["reddit.com", "www.reddit.com", "old.reddit.com", "api.reddit.com", "oauth.reddit.com", "gateway.reddit.com"]
DNS_SERVERS = ["8.8.8.8", ""]


def resolve(host):
    for server in DNS_SERVERS:
        cmd = ["dig", "+short", "+time=2", "+tries=1", host]
        if server:
            cmd.append(f"@{server}")
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=8)
            addrs = [l.strip().rstrip(".") for l in r.stdout.split("\n")]
            v4 = [a for a in addrs if a.count(".") == 3 and ":" not in a]
            if v4:
                return v4
        except Exception:
            pass
    return []


v4 = set()
for host in HOSTS:
    for addr in resolve(host):
        try:
            ipaddress.ip_address(addr)
            v4.add(f"{addr}/32")
        except ValueError:
            pass

entries = [{"hostname": c, "ip": "", "ips": []} for c in sorted(v4, key=lambda x: ipaddress.ip_network(x))]

with open(OUT, "w") as f:
    json.dump(entries, f, indent=2, ensure_ascii=False)

print(f"Updated {OUT}: {len(entries)} IPv4 ranges")
