#!/usr/bin/env python3
"""Update deepseek.txt — DeepSeek IPv4 ranges (expanded DNS + covering prefixes).

DeepSeek has no published IP feed and no dedicated ASN. Main site/API sit on
Amazon CloudFront; cdn/static use third-party Chinese CDNs; status is on
Aliyun. We resolve a broader host list and prefer RIPEstat covering prefixes
(capped at /20) over fragile lone /32s. Do not dump all of CloudFront —
mark the CDN limit in services/README.md.
"""
import json, urllib.request, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "deepseek.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

HOSTS = [
    "deepseek.com",
    "www.deepseek.com",
    "chat.deepseek.com",
    "api.deepseek.com",
    "cdn.deepseek.com",
    "static.deepseek.com",
    "download.deepseek.com",
    "status.deepseek.com",
    "fe-static.deepseek.com",
    "files.deepseek.com",
    "platform.deepseek.com",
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
resolved = []
for host in HOSTS:
    for addr in resolve(host):
        resolved.append(addr)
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
