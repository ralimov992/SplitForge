#!/usr/bin/env python3
"""Обновляет azure.txt / azure.v6.txt — Microsoft Azure Service Tags (Public)"""
import json, re, urllib.request, ipaddress, os, sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "azure.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network

# Download page → ServiceTags_Public_*.json (verified working 2026-12-04, #45/#46).
DETAILS_URL = "https://www.microsoft.com/en-us/download/details.aspx?id=56519"
JSON_URL_RE = re.compile(
    r'https://download\.microsoft\.com/download/[^"\\\s]+ServiceTags_Public[^"\\\s]*\.json',
    re.IGNORECASE,
)
UA = {"User-Agent": "Mozilla/5.0 (compatible; SplitForge/1.0)", "Accept": "*/*"}

# Conservative MSFT ARIN allocations only. Used when Service Tags download fails.
# Not a substitute for the weekly JSON — omit non-Microsoft space (e.g. 51.0.0.0/8).
AZURE_FALLBACK = [
    "13.64.0.0/11", "13.96.0.0/13", "13.104.0.0/14",
    "20.33.0.0/16", "20.34.0.0/15", "20.36.0.0/14",
    "20.40.0.0/13", "20.48.0.0/12", "20.64.0.0/10", "20.128.0.0/16",
    "40.64.0.0/13", "40.74.0.0/15", "40.76.0.0/14", "40.80.0.0/12",
    "40.96.0.0/12", "40.112.0.0/13", "40.120.0.0/14", "40.124.0.0/16",
    "104.40.0.0/13", "104.208.0.0/13",
]


def _fetch(url, timeout=60):
    req = urllib.request.Request(url, headers=UA)
    return urllib.request.urlopen(req, timeout=timeout).read()


def resolve_service_tags_url():
    html = _fetch(DETAILS_URL, timeout=30).decode("utf-8", errors="replace")
    match = JSON_URL_RE.search(html)
    if not match:
        raise RuntimeError(f"ServiceTags_Public JSON URL not found on {DETAILS_URL}")
    return match.group(0)


def load_service_tags():
    json_url = resolve_service_tags_url()
    data = json.loads(_fetch(json_url))
    if not isinstance(data, dict) or "values" not in data:
        raise RuntimeError(f"Unexpected Service Tags JSON from {json_url}")
    return data, json_url


data = None
try:
    data, json_url = load_service_tags()
except Exception as e:
    print(
        f"Warning: Azure Service Tags download failed ({e}); using embedded MSFT fallback",
        file=sys.stderr,
    )
    data = {"values": [{"properties": {"addressPrefixes": AZURE_FALLBACK}}]}

v4 = set()
v6 = set()
for entry in data.get("values", []):
    prefixes = entry.get("properties", {}).get("addressPrefixes", [])
    for cidr in prefixes:
        add_network(v4, v6, cidr)

v4 = [str(n) for n in ipaddress.collapse_addresses(ipaddress.ip_network(x) for x in v4)]
v6 = [str(n) for n in ipaddress.collapse_addresses(ipaddress.ip_network(x) for x in v6)]

write_service_lists(OUT, v4, v6=v6)
