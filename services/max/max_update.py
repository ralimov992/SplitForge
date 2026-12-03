#!/usr/bin/env python3
"""Update max.txt — MAX messenger IPv4 ranges (dedicated VK prefix + DNS).

MAX runs on VK Company networks (AS47764). Public reporting and BGP show a
dedicated /20 for MAX (155.212.192.0/20). Mail.ru / OK.ru share broader VK
ASNs — do not dump the full VK set here (select "vk" for that).

Script seeds the dedicated /20, resolves max.ru / oneme.ru hosts, and adds
RIPEstat covering prefixes (capped at /20) only for addresses outside the
known block.
"""
import json, urllib.request, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "max.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

# Dedicated MAX allocation inside AS47764 (4096 addresses)
KNOWN = [
    "155.212.192.0/20",
]

HOSTS = [
    "max.ru",
    "www.max.ru",
    "web.max.ru",
    "download.max.ru",
    "i.max.ru",
    "help.max.ru",
    "i.oneme.ru",
    "api.oneme.ru",
    "web.oneme.ru",
    "api-gost.oneme.ru",
    "download.cdn.oneme.ru",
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
for c in KNOWN:
    try:
        v4.add(str(ipaddress.ip_network(c, strict=False)))
    except ValueError:
        pass

resolved = []
for host in HOSTS:
    for addr in resolve(host):
        resolved.append(addr)
        try:
            ip = ipaddress.ip_address(addr)
            if any(ip in ipaddress.ip_network(c, strict=False) for c in KNOWN):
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
