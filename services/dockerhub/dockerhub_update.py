#!/usr/bin/env python3
"""Обновляет dockerhub.txt — Docker Hub IP ranges (Cloudflare + AWS)"""
import json, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "dockerhub.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

HOSTS = ["hub.docker.com", "registry-1.docker.io", "auth.docker.io", "index.docker.io", "production.cloudflare.docker.com", "download.docker.com"]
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

if not v4:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

with open(OUT, "w") as f:
    f.write("\n".join(sorted(v4, key=lambda x: ipaddress.ip_network(x))) + "\n")

print(f"Updated {OUT}: {len(v4)} IPv4 ranges")
