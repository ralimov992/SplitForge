#!/usr/bin/env python3
"""Обновляет digitalocean.txt — DigitalOcean IP ranges (RIPE stat AS14061 + DNS)"""
import json, urllib.request, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "digitalocean.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

HOSTS = ["www.digitalocean.com", "cloud.digitalocean.com", "status.digitalocean.com", "api.digitalocean.com"]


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
        r = None
        for _srv in ("8.8.8.8", ""):
            _cmd = ["dig", "+short", "+time=2", "+tries=1", host] + ([f"@{_srv}"] if _srv else [])
            try:
                r = subprocess.run(_cmd, capture_output=True, text=True, timeout=5)
                if r.returncode == 0 and r.stdout.strip():
                    break
            except Exception:
                r = None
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

if not v4:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

with open(OUT, "w") as f:
    f.write("\n".join(sorted(v4, key=lambda x: ipaddress.ip_network(x))) + "\n")

print(f"Updated {OUT}: {len(v4)} IPv4 ranges")
