#!/usr/bin/env python3
"""Update wildberries.txt — Wildberries / WB IPv4 ranges (RIPEstat ASN + DNS).

Covers LLC Wildberries ASNs: AS57073 (main), AS49053 (WB-TECH), AS201512
(company CDN), AS213105 (eApteka), plus regional AS201513 (KZ), AS211517 (GE),
AS215070 (BY). Wholesale third-party CDNs (ServicePipe, Cloudflare, etc.) are
not pulled; brand hosts outside these ASNs are added as DNS /32.
"""
import json, urllib.request, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "wildberries.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

ASNS = [
    "AS57073", "AS49053", "AS201512", "AS213105",
    "AS201513", "AS211517", "AS215070",
]
HOSTS = [
    "wildberries.ru", "www.wildberries.ru", "global.wildberries.ru",
    "seller.wildberries.ru", "wb.ru", "www.wb.ru",
    "eapteka.ru", "www.eapteka.ru",
]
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
