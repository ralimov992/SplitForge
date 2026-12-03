#!/usr/bin/env python3
"""Update gitlab.txt — GitLab.com IPv4 ranges (docs + DNS covering prefixes).

Official docs (https://docs.gitlab.com/user/gitlab_com/):
- Web/API fleet: 34.74.90.64/28, 34.74.226.0/24
- Container registry / CDN / Pages static addresses
- gitlab.com UI is fronted by Cloudflare — do not dump all of Cloudflare;
  use covering RIPEstat prefixes for resolved CF edges and mark the limit
  in services/README.md.
"""
import json, urllib.request, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "gitlab.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

# From GitLab.com settings docs (stable GitLab-owned / documented endpoints)
KNOWN = [
    "34.74.90.64/28",
    "34.74.226.0/24",
    "35.227.35.254/32",   # registry.gitlab.com
    "34.149.22.116/32",   # cdn.registry.gitlab-static.net
    "35.185.44.232/32",   # gitlab.io (Pages)
]

HOSTS = [
    "gitlab.com",
    "www.gitlab.com",
    "registry.gitlab.com",
    "gitlab.io",
    "docs.gitlab.com",
    "about.gitlab.com",
    "cdn.registry.gitlab-static.net",
    "customers.gitlab.com",
    "status.gitlab.com",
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
    # Reject overly broad BGP parents (e.g. GCP /14) — fall back to /32.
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
