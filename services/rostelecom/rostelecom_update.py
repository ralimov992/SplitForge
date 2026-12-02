#!/usr/bin/env python3
"""Update rostelecom.txt — Rostelecom CDN/infra IPv4 ranges (RIPEstat ASN + DNS).

Includes AS8342 (RTCOMM-AS / JSC RTComm.RU hosting subsidiary) and AS34879
(CCT-AS / NGENIX content CDN; historically RT ecosystem, brand/CDN hosts).

Excludes AS12389 (ROSTELECOM-AS): ~3000+ prefixes / tens of millions of
addresses — inseparable last-mile + customer dump. Corporate/CDN hosts that
live only in AS12389 are added as DNS /32 when not covered by the ASNs above.
Also skips residential cable AS42610 (NCNET/Onlime) and regional last-mile ASNs.
"""
import json, urllib.request, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "rostelecom.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

ASNS = ["AS8342", "AS34879"]
HOSTS = [
    "rt.ru", "www.rt.ru", "cdn.rt.ru", "lk.rt.ru",
    "ngenix.net", "www.ngenix.net",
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
