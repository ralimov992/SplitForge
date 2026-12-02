#!/usr/bin/env python3
"""Update tele2.txt — t2 / Tele2 (T2 Mobile LLC) IPv4 ranges (RIPEstat ASN + DNS).

Uses all aut-num under ORG-MCC1-RIPE (T2 Mobile LLC): AS12958, AS15378,
AS34287, AS41330, AS41592, AS42437, AS48092, AS48190. Aggregate space is
modest (~0.3M addresses) — not a wholesale dump of RU internet — so the full
operator org set is included (regional mobile + content-adjacent peering).

Brand sites (t2.ru / tele2.ru) currently resolve on NGENIX (AS34879); those
IPs are added as DNS /32 here. Shared third-party CDN ASNs are not pulled.
"""
import json, urllib.request, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "tele2.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

ASNS = [
    "AS12958", "AS15378", "AS34287", "AS41330",
    "AS41592", "AS42437", "AS48092", "AS48190",
]
HOSTS = [
    "t2.ru", "www.t2.ru", "tele2.ru", "www.tele2.ru",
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
