#!/usr/bin/env python3
"""Update akamai.txt / akamai.v6.txt — Akamai CDN edge ranges.

Primary inbound source: RIPEstat announced-prefixes for core Akamai CDN ASNs
(AS20940, AS16625) after as-overview confirmation. These carry client-facing
edges used for split tunneling.

Optional merge: Akamai Origin IP ACL CIDR lists (property-manager txt under
techdocs). That feed is intentionally short (a handful of wide aggregates for
origin allowlists / egress from edges to customer origins). It is not a full
edge inventory and must not be treated as the sole source — a size compare of
that feed against the ASN-derived on-disk list is a false shrink alarm.
"""
import json
import os
import sys
import urllib.request

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "akamai.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network

# Origin ACL (egress-to-origin); short by design — supplementary only.
V4_URL = "https://techdocs.akamai.com/property-manager/pdfs/akamai_ipv4_CIDRs.txt"
V6_URL = "https://techdocs.akamai.com/property-manager/pdfs/akamai_ipv6_CIDRs.txt"
ASNS = ["AS20940", "AS16625"]
UA = {"User-Agent": "SplitForge/1.0"}


def fetch_lines(url):
    req = urllib.request.Request(url, headers=UA)
    text = urllib.request.urlopen(req, timeout=30).read().decode()
    return [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.strip().startswith("#")]


def ripe_asn_ok(asn):
    url = f"https://stat.ripe.net/data/as-overview/data.json?resource={asn}"
    data = json.loads(urllib.request.urlopen(url, timeout=30).read())
    holder = (data.get("data") or {}).get("holder") or ""
    if "akamai" not in holder.lower():
        raise ValueError(f"{asn} holder is not Akamai: {holder!r}")
    return holder


def ripe_prefixes(asn):
    url = f"https://stat.ripe.net/data/announced-prefixes/data.json?resource={asn}"
    data = json.loads(urllib.request.urlopen(url, timeout=60).read())
    return [p["prefix"] for p in (data.get("data") or {}).get("prefixes") or [] if p.get("prefix")]


v4 = set()
v6 = set()

try:
    for cidr in fetch_lines(V4_URL):
        add_network(v4, v6, cidr)
except Exception as e:
    print(f"Warning: Akamai IPv4 Origin IP ACL feed failed: {e}", file=sys.stderr)

try:
    for cidr in fetch_lines(V6_URL):
        add_network(v4, v6, cidr)
except Exception as e:
    print(f"Warning: Akamai IPv6 Origin IP ACL feed failed: {e}", file=sys.stderr)

asn_ok = False
for asn in ASNS:
    try:
        holder = ripe_asn_ok(asn)
        print(f"Info: {asn} holder confirmed: {holder}", file=sys.stderr)
        for prefix in ripe_prefixes(asn):
            if add_network(v4, v6, prefix):
                asn_ok = True
    except Exception as e:
        print(f"Warning: RIPEstat {asn} failed: {e}", file=sys.stderr)

if not asn_ok:
    print("Error: Akamai ASN prefixes unavailable, keeping existing data", file=sys.stderr)
    sys.exit(1)

if not v4 and not v6:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

write_service_lists(OUT, v4, v6=v6)
