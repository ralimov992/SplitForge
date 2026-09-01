#!/usr/bin/env python3
"""Обновляет telegram.txt — Telegram IP ranges (официальный cidr.txt + RIPEstat ASN + DNS)"""
import json, urllib.request, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "telegram.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

CIDR_URL = "https://core.telegram.org/resources/cidr.txt"
ASNS = ["AS62041", "AS59930", "AS44907"]
HOSTS = ["web.telegram.org", "webk.telegram.org", "webz.telegram.org"]

FALLBACK = [
    "91.108.4.0/22", "91.108.8.0/22", "91.108.12.0/22", "91.108.16.0/22",
    "91.108.20.0/22", "91.108.56.0/22", "149.154.160.0/20",
]

nets = set()

try:
    d = urllib.request.urlopen(CIDR_URL, timeout=15).read().decode()
    for line in d.splitlines():
        line = line.strip()
        try:
            net = ipaddress.ip_network(line, strict=False)
            if net.version == 4:
                nets.add(net)
        except ValueError:
            pass
except Exception:
    pass

for asn in ASNS:
    try:
        data = json.loads(urllib.request.urlopen(
            f"https://stat.ripe.net/data/announced-prefixes/data.json?resource={asn}", timeout=30).read())
        for p in data.get("data", {}).get("prefixes", []):
            try:
                net = ipaddress.ip_network(p["prefix"], strict=False)
                if net.version == 4:
                    nets.add(net)
            except (ValueError, KeyError):
                pass
    except Exception:
        pass

if not nets:
    print("Warning: both cidr.txt and RIPEstat unreachable, using embedded fallback only")

for line in FALLBACK:
    nets.add(ipaddress.ip_network(line, strict=False))

covered = list(nets)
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
                if addr.version == 4 and not any(addr in c for c in covered):
                    nets.add(ipaddress.ip_network(f"{addr}/32"))
            except ValueError:
                pass
    except Exception:
        pass

if not nets:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

aggregated = list(ipaddress.collapse_addresses(nets))

with open(OUT, "w") as f:
    f.write("\n".join(str(c) for c in sorted(aggregated)) + "\n")

print(f"Updated {OUT}: {len(aggregated)} IPv4 ranges")
