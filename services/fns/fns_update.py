#!/usr/bin/env python3
"""Update fns.txt — FNS (Federal Tax Service) IPv4 ranges (DNS only).

No clean dedicated ASN: public frontends live on Rostelecom (AS12389) and
NGENIX CDN (AS34879). Pulling those ASNs would drag in unrelated networks.
DNS /32 only. GeoDNS / shared-CDN risk: dig outside RU and NGENIX IPs may
serve other sites on the same address.
"""
import ipaddress, os, sys, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "fns.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

HOSTS = [
    "nalog.gov.ru", "www.nalog.gov.ru", "nalog.ru", "www.nalog.ru",
    "lkfl.nalog.ru", "lkfl2.nalog.ru", "lkul.nalog.ru", "lkip.nalog.ru",
    "lkip2.nalog.ru", "lknpd.nalog.ru", "egrul.nalog.ru", "service.nalog.ru",
    "npd.nalog.ru", "goskey.ru",
]
DNS_SERVERS = ["8.8.8.8", ""]


def resolve(host):
    for server in DNS_SERVERS:
        cmd = ["dig", "+short", "+time=2", "+tries=1", "A", host]
        if server:
            cmd.append(f"@{server}")
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=8)
            addrs = []
            for line in r.stdout.split("\n"):
                a = line.strip().rstrip(".")
                try:
                    ip = ipaddress.ip_address(a)
                    if ip.version == 4:
                        addrs.append(str(ip))
                except ValueError:
                    pass
            if addrs:
                return addrs
        except Exception:
            pass
    return []


v4 = set()
for host in HOSTS:
    for addr in resolve(host):
        v4.add(f"{addr}/32")

if not v4:
    print("Error: no ranges collected, keeping existing data", file=sys.stderr)
    sys.exit(1)

with open(OUT, "w") as f:
    f.write("\n".join(sorted(v4, key=lambda x: ipaddress.ip_network(x))) + "\n")

print(f"Updated {OUT}: {len(v4)} IPv4 ranges")
