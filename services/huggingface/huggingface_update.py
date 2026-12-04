#!/usr/bin/env python3
"""Update huggingface.txt — Hugging Face Hub IP ranges.

Official source: https://huggingface.co/.well-known/meta.json
- hubDomains / cdnDomains / lfsDomains → DNS (+ covering ≤ /20)
- cdnIps → inbound CDN edge addresses published by HF
Skip hubNatIps / spacesNatIps / inferenceNatIps (egress NAT) and bare
Amazon S3 hostnames (foreign cloud, not HF-owned). Verified 2026-12-04 (#47).
"""
import json, urllib.request, ipaddress, os, sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "huggingface.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network, add_address, resolve_host, covering_prefix

META_URL = "https://huggingface.co/.well-known/meta.json"
FALLBACK_HOSTS = [
    "huggingface.co",
    "hf.co",
    "huggingface.com",
    "cdn-lfs.hf.co",
    "cdn-lfs-us-1.hf.co",
    "cdn-lfs-eu-1.hf.co",
    "us.aws.cdn.hf.co",
    "us.gcp.cdn.hf.co",
]


def skip_host(host):
    h = host.lower().rstrip(".")
    if h.endswith(".amazonaws.com") or h == "amazonaws.com":
        return True
    return False


v4 = set()
v6 = set()
hosts = list(FALLBACK_HOSTS)

try:
    meta = json.loads(urllib.request.urlopen(META_URL, timeout=30).read())
    for key in ("hubDomains", "cdnDomains", "lfsDomains"):
        for host in meta.get(key, []) or []:
            if isinstance(host, str) and host and not skip_host(host):
                hosts.append(host)
    for family_ips in (meta.get("cdnIps") or {}).values():
        for ip in family_ips or []:
            add_address(v4, v6, ip)
except Exception as e:
    print(f"Warning: Hugging Face meta.json failed: {e}", file=sys.stderr)

# de-dupe hosts preserving order
seen = set()
uniq_hosts = []
for h in hosts:
    if h not in seen:
        seen.add(h)
        uniq_hosts.append(h)

resolved = []
for host in uniq_hosts:
    for addr in resolve_host(host):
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
