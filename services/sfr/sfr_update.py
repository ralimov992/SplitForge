#!/usr/bin/env python3
"""Update sfr.txt — SFR (Social Fund of Russia) IPv4 ranges (RIPEstat ASN + DNS).

AS34851 and AS199922 are dedicated SFR/PFR ASNs. DNS for sfr.gov.ru / pfr.gov.ru
lands inside them. GeoDNS risk is low for these hosts but noted for consistency.
"""
import json, urllib.request, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "sfr.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

ASNS = ["AS34851", "AS199922"]
HOSTS = [
    "sfr.gov.ru", "www.sfr.gov.ru", "lk.sfr.gov.ru",
    "pfr.gov.ru", "www.pfr.gov.ru", "es.pfrf.ru",
]
DNS_SERVERS = ["8.8.8.8", ""]


def resolve(host):
    for server in DNS_SERVERS:
        cmd = ["dig", "+short", "+time=2", "+tries=1", "A", host]
        if server:
            cmd.append(f"@{server}")
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=8)
            addrs = []
            for line in r.stdout.split("\n"):
                a = line.strip().rstrip(".")
                try:
                    ip = ipaddress.ip_address(a)
                    if ip.version == 4:
                        addrs.append(str(ip))
                except ValueError:
                    pass
            if addrs:
                return addrs
        except Exception:
            pass
    return []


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

covered = list(v4)
for host in HOSTS:
    for addr in resolve(host):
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
