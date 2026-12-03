#!/usr/bin/env python3
"""Update gazprombank.txt — Gazprombank IPv4 ranges (own ASNs + covering).

Gazprombank-owned: AS35022, AS48033, AS51536. The public website currently
resolves into AS209030 (Kaspersky Lab / KDP) — shared protection edge.
Do NOT dump AS209030 wholesale. Prefer RIPEstat covering prefixes (capped
at /20) for brand hosts outside bank ASNs.
"""
import json, urllib.request, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "gazprombank.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

ASNS = ["AS35022", "AS48033", "AS51536"]
HOSTS = [
    "gazprombank.ru", "www.gazprombank.ru", "gpb.ru", "www.gpb.ru",
    "ib.gazprombank.ru", "online.gazprombank.ru",
]
DNS_SERVERS = ["8.8.8.8", ""]


def resolve(host):
    for server in DNS_SERVERS:
        cmd = ["dig", "+short", "+time=2", "+tries=1", host]
        if server:
            cmd.append(f"@{server}")
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=8)
            v4 = []
            for line in r.stdout.split("\n"):
                a = line.strip().rstrip(".")
                try:
                    ip = ipaddress.ip_address(a)
                    if ip.version == 4:
                        v4.append(str(ip))
                except ValueError:
                    pass
            if v4:
                return v4
        except Exception:
            pass
    return []


def covering_prefix(addr):
    try:
        data = json.loads(urllib.request.urlopen(
            f"https://stat.ripe.net/data/network-info/data.json?resource={addr}", timeout=20).read())
        prefix = data.get("data", {}).get("prefix")
        if prefix:
            net = ipaddress.ip_network(prefix, strict=False)
            if net.version == 4 and net.prefixlen >= 20:
                return str(net)
    except Exception:
        pass
    return None


v4 = set()
for asn in ASNS:
    try:
        data = json.loads(urllib.request.urlopen(
            f"https://stat.ripe.net/data/announced-prefixes/data.json?resource={asn}", timeout=30).read())
        for p in data.get("data", {}).get("prefixes", []):
            try:
                net = ipaddress.ip_network(p["prefix"], strict=False)
                if net.version == 4:
                    v4.add(str(net))
            except (ValueError, KeyError):
                pass
    except Exception:
        pass

resolved = []
for host in HOSTS:
    for addr in resolve(host):
        resolved.append(addr)
        try:
            ip = ipaddress.ip_address(addr)
            if any(ip in ipaddress.ip_network(c, strict=False) for c in list(v4)):
                continue
        except ValueError:
            continue
        prefix = covering_prefix(addr)
        if prefix:
            v4.add(prefix)
        else:
            v4.add(f"{addr}/32")

covered = list(v4)
for addr in resolved:
    try:
        ip = ipaddress.ip_address(addr)
        if not any(ip in ipaddress.ip_network(c, strict=False) for c in covered):
            v4.add(f"{addr}/32")
    except ValueError:
        pass

if not v4:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

with open(OUT, "w") as f:
    f.write("\n".join(sorted(v4, key=lambda x: ipaddress.ip_network(x))) + "\n")

print(f"Updated {OUT}: {len(v4)} IPv4 ranges")
