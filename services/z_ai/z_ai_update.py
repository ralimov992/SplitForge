#!/usr/bin/env python3
"""Update z_ai.txt — Zhipu AI / GLM / Z.ai IP ranges (DNS + covering prefixes).

No published inbound IP feed and no dedicated ASN (RIPEstat search empty for
zhipu/bigmodel). Client paths sit on Alibaba Cloud ALB/GA, Taobao/EdgeOne CDN
edges, and Mintlify docs. Prefer RIPEstat covering prefixes (capped at /20)
over fragile lone /32s. Aliyun parent announcements are typically /17–/18, so
covering drops them and the list stays short by design — do not dump Aliyun
or Taobao ASNs wholesale (mark the CDN limit in services/README.md).
"""
import os, sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "z_ai.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network, add_address, resolve_host, covering_prefix

# Inbound product / API / static / docs hosts. Skip corporate marketing CDNs
# (zhipuai.cn, chatglm.cn) — shared Chinese edges, not the Z.ai/BigModel path.
HOSTS = [
    "z.ai",
    "chat.z.ai",
    "api.z.ai",
    "image.z.ai",
    "zcode.z.ai",
    "zchat.z.ai",
    "docs.z.ai",
    "open.bigmodel.cn",
    "www.bigmodel.cn",
    "bigmodel.cn",
    "api.bigmodel.cn",
    "cdn.bigmodel.cn",
    "static.bigmodel.cn",
]
DNS_SERVERS = ["8.8.8.8", ""]


def resolve(host):
    return resolve_host(host, DNS_SERVERS)


v4 = set()
v6 = set()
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
