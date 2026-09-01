#!/usr/bin/env python3
"""Обновляет exa.txt — exa.ai IP ranges (DNS + Vercel CDN)"""
import json, ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "exa.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

# Vercel CDN диапазоны
VERCEL = ["64.239.0.0/16", "76.223.0.0/16", "76.76.21.0/24"]

HOSTS = [
    "exa.ai", "api.exa.ai", "docs.exa.ai",
    "dashboard.exa.ai", "search.exa.ai",
    "auth.exa.ai", "cdn.exa.ai",
]


v4 = set()
for c in VERCEL:
    try:
        v4.add(str(ipaddress.ip_network(c, strict=False)))
    except ValueError:
        pass

for host in HOSTS:
    try:
        r = None
        for _srv in ("8.8.8.8", ""):
            _cmd = ["dig", "+short", "+time=2", "+tries=1", host] + ([f"@{_srv}"] if _srv else [])
            try:
                r = subprocess.run(_cmd, capture_output=True, text=True, timeout=5)
                if r.returncode == 0 and r.stdout.strip():
                    break
            except Exception:
                r = None
        for line in r.stdout.strip().split("\n"):
            line = line.strip().rstrip(".")
            try:
                addr = ipaddress.ip_address(line)
                if addr.version == 4:
                    v4.add(f"{addr}/32")
            except ValueError:
                pass
    except Exception:
        pass

if not v4:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

with open(OUT, "w") as f:
    f.write("\n".join(sorted(v4, key=lambda x: ipaddress.ip_network(x))) + "\n")

print(f"Updated {OUT}: {len(v4)} IPv4 ranges")