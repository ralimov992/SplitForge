#!/usr/bin/env python3
"""Обновляет digitalocean.json — DigitalOcean IP ranges (RIPE stat AS14061 + DNS)"""
import json, urllib.request, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_JSON = os.path.join(SCRIPT_DIR, "digitalocean.json")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_JSON

HOSTS = ["www.digitalocean.com", "cloud.digitalocean.com", "status.digitalocean.com", "api.digitalocean.com"]

DNS_SERVER = "8.8.8.8"

v4 = set()

try:
    data = json.loads(urllib.request.urlopen("https://stat.ripe.net/data/announced-prefixes/data.json?resource=AS14061", timeout=30).read())
    for p in data.get("data", {}).get("prefixes", []):
        try:
            net = ipaddress.ip_network(p["prefix"], strict=False)
            if net.version == 4:
                v4.add(str(net))
        except (ValueError, KeyError):
            pass
except Exception:
    pass

for host in HOSTS:
    try:
        r = subprocess.run(["dig", "+short", host, f"@{DNS_SERVER}"], capture_output=True, text=True, timeout=10)
        for line in r.stdout.strip().split("\n"):
            line = line.strip().rstrip(".")
            try:
                addr = ipaddress.ip_address(line)
                if addr.version == 4 and not any(addr in ipaddress.ip_network(c, strict=False) for c in list(v4)):
                    v4.add(f"{addr}/32")
            except ValueError:
                pass
    except Exception:
        pass

entries = [{"hostname": c, "ip": "", "ips": []} for c in sorted(v4, key=lambda x: ipaddress.ip_network(x))]

with open(OUT, "w") as f:
    json.dump(entries, f, indent=2, ensure_ascii=False)

print(f"Updated {OUT}: {len(entries)} IPv4 ranges")
