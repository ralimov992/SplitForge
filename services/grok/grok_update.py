#!/usr/bin/env python3
"""Обновляет grok.txt — Grok/x.ai IP ranges + Cursor backends (Grok Build).

Grok checkbox must cover Cursor API/CDN domains (former Cursor / Grok Build).
Uses shared HOSTS from services/cursor/cursor_update.py (same idea as GitHub
baking Copilot hosts into github_update.py) and also unions the sibling
cursor.txt / cursor.v6.txt snapshot when present so Grok ⊇ Cursor.
Standalone `cursor` service remains for users who want only Cursor.
"""
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "grok.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_address, add_network, resolve_host

_CURSOR_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "cursor"))
if _CURSOR_DIR not in sys.path:
    sys.path.insert(0, _CURSOR_DIR)
from cursor_update import HOSTS as CURSOR_HOSTS

HOSTS = ["x.ai", "grok.com", "auth.grokusercontent.com", "assets.grok.com"]


def merge_file(path, v4, v6):
    if not os.path.exists(path):
        return
    with open(path) as f:
        for line in f:
            cidr = line.strip()
            if cidr:
                add_network(v4, v6, cidr)


v4 = set()
v6 = set()
for host in HOSTS + list(CURSOR_HOSTS):
    for addr in resolve_host(host):
        add_address(v4, v6, addr)

# Include committed Cursor snapshot so Grok always covers the cursor service lists.
merge_file(os.path.join(_CURSOR_DIR, "cursor.txt"), v4, v6)
merge_file(os.path.join(_CURSOR_DIR, "cursor.v6.txt"), v4, v6)

if not v4 and not v6:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

write_service_lists(OUT, v4, v6=v6)
