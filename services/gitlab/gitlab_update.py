#!/usr/bin/env python3
"""Update gitlab.txt — GitLab.com IP ranges (docs + DNS covering prefixes).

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

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network, add_address, resolve_host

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
    return resolve_host(host, DNS_SERVERS)


def covering_prefix(addr):
    try:
        data = json.loads(urllib.request.urlopen(
            f"https://stat.ripe.net/data/network-info/data.json?resource={addr}", timeout=20).read())
        prefix = data.get("data", {}).get("prefix")
        if prefix:
            net = ipaddress.ip_network(prefix, strict=False)
            if net.version == 4 and net.prefixlen >= 20:
                return str(net)
            if net.version == 6 and net.prefixlen >= 32:
                return str(net)
    except Exception:
        pass
    return None


v4 = set()
v6 = set()
for c in KNOWN:
    add_network(v4, v6, c)

resolved = []
for host in HOSTS:
    for addr in resolve(host):
        resolved.append(addr)
        prefix = covering_prefix(addr)
        if prefix:
            add_network(v4, v6, prefix)
        else:
            add_address(v4, v6, addr)

covered = list(v4) + list(v6)
for addr in resolved:
    add_address(v4, v6, addr, covered=covered)

if not v4 and not v6:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

write_service_lists(OUT, v4, v6=v6)
