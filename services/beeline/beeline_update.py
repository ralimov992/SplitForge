#!/usr/bin/env python3
"""Update beeline.txt — Beeline CDN/infra IPv4 ranges (RIPEstat ASN + DNS).

Uses AS16345 (BEE-AS / brand and mobile infra), AS29125 (TATINT-AS / VimpelCom),
and AS57363 (CDNvideo-AS) — content CDN brand historically tied to the Beeline
delivery stack (separate RIPE LIR; included as CDN affiliate, not wholesale ISP).

Excludes AS3216 (SOVAM-AS main transit, ~1M mixed addresses) and AS8402
(CORBINA-AS, predominantly residential broadband).
"""
import json, urllib.request, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "beeline.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

ASNS = ["AS16345", "AS29125", "AS57363"]
HOSTS = [
    "beeline.ru", "www.beeline.ru",
    "cdnvideo.ru", "www.cdnvideo.ru", "cdnvideo.com", "www.cdnvideo.com",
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
