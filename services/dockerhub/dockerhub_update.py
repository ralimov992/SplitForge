#!/usr/bin/env python3
"""Обновляет dockerhub.txt — Docker Hub IP ranges (Cloudflare + AWS)"""
import json, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "dockerhub.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network, add_address, resolve_host

HOSTS = ["hub.docker.com", "registry-1.docker.io", "auth.docker.io", "index.docker.io", "production.cloudflare.docker.com", "download.docker.com"]
DNS_SERVERS = ["8.8.8.8", ""]


def resolve(host):
    return resolve_host(host, DNS_SERVERS)


v4 = set()
v6 = set()
for host in HOSTS:
    for addr in resolve(host):
        add_address(v4, v6, addr)

if not v4 and not v6:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

write_service_lists(OUT, v4, v6=v6)
