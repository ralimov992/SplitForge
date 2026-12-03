#!/usr/bin/env python3
"""Обновляет github.txt из api.github.com/meta + DNS GitHub Copilot"""
import json, urllib.request, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "github.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network, add_address, resolve_host

# GitHub Copilot endpoints — резолвятся динамически, в meta.json их нет
COPILOT_HOSTS = [
    "copilot-proxy.githubusercontent.com",
    "copilot-telemetry.githubusercontent.com",
    "copilot-telemetry-service.githubusercontent.com",
    "api.githubcopilot.com",
    "copilot.individual.githubcopilot.com",
    "copilot-proxy.individual.githubcopilot.com",
    "copilot-proxy.business.githubcopilot.com",
    "copilot.github.com",
]

data = json.loads(urllib.request.urlopen("https://api.github.com/meta", timeout=15).read())

v4 = set()
v6 = set()
for key in ["api", "web", "git", "hooks", "pages", "importer", "github_enterprise_importer"]:
    for cidr in data.get(key, []):
        try:
            net = ipaddress.ip_network(cidr, strict=False)
            if net.version == 4:
                v4.add(str(net))
            else:
                v6.add(str(net))
        except ValueError:
            pass

for host in COPILOT_HOSTS:
    for addr in resolve_host(host):
        add_address(v4, v6, addr)

if not v4 and not v6:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

write_service_lists(OUT, v4, v6=v6)
