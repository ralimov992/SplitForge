#!/usr/bin/env python3
"""Update reddit.txt — Reddit IPv4 ranges (DNS + Fastly covering prefixes).

Reddit has no dedicated ASN; client traffic is on Fastly (AS54113). Prefer
RIPEstat covering prefixes for resolved edges (typically /22 inside
151.101.0.0/16) over fragile lone /32s. Do not dump all of Fastly —
mark the CDN limit in services/README.md.
"""
import json, urllib.request, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "reddit.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

HOSTS = [
    "reddit.com", "www.reddit.com", "old.reddit.com",
    "api.reddit.com", "oauth.reddit.com", "gateway.reddit.com",
    "i.redd.it", "v.redd.it", "preview.redd.it",
    "styles.redditmedia.com", "www.redditstatic.com",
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
