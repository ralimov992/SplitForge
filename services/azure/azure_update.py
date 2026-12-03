#!/usr/bin/env python3
"""Обновляет azure.txt / azure.v6.txt — Microsoft Azure IP ranges"""
import json, urllib.request, ipaddress, os, sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "azure.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network

# Microsoft публикует Azure IP ranges: https://www.microsoft.com/en-us/download/details.aspx?id=56519
# Прямая ссылка на JSON (обновляется еженедельно)
url = "https://www.microsoft.com/en-us/download/details.aspx?id=56519"
try:
    data = json.loads(urllib.request.urlopen("https://download.microsoft.com/download/7/1/D/71D86715-5596-4529-9B13-DA13A5DE5B63/ServiceTags_Public_*.json", timeout=30).read())
except Exception:
    # Fallback: составные диапазоны Azure
    AZURE_FALLBACK = [
        "13.64.0.0/11", "13.96.0.0/11", "13.104.0.0/14",
        "20.33.0.0/16", "20.34.0.0/15", "20.36.0.0/14",
        "20.40.0.0/13", "20.48.0.0/14", "20.52.0.0/16",
        "20.53.0.0/16", "20.54.0.0/15", "20.56.0.0/14",
        "20.60.0.0/14", "20.64.0.0/10",
        "20.128.0.0/16", "20.129.0.0/16",
        "40.64.0.0/10", "40.90.0.0/16",
        "51.0.0.0/8",
        "104.40.0.0/13", "104.208.0.0/13",
    ]
    data = {"addressPrefixes": AZURE_FALLBACK}

v4 = set()
v6 = set()
for entry in data.get("values", data.get("addressPrefixes", [])):
    if isinstance(entry, str):
        prefixes = [entry]
    else:
        prefixes = entry.get("properties", {}).get("addressPrefixes", [])
    for cidr in prefixes:
        add_network(v4, v6, cidr)

write_service_lists(OUT, v4, v6=v6)
