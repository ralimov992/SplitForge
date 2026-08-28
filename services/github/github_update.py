#!/usr/bin/env python3
"""Обновляет github.json из api.github.com/meta + DNS GitHub Copilot"""
import json, urllib.request, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_JSON = os.path.join(SCRIPT_DIR, "github.json")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_JSON
DNS = "8.8.8.8"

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
for key in ["api", "web", "git", "hooks", "pages", "importer", "github_enterprise_importer"]:
    for cidr in data.get(key, []):
        try:
            net = ipaddress.ip_network(cidr, strict=False)
            if net.version == 4:
                v4.add(str(net))
        except ValueError:
            pass

for host in COPILOT_HOSTS:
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