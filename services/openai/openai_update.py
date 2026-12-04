#!/usr/bin/env python3
"""Update openai.txt — OpenAI/ChatGPT inbound edges (DNS + covering ≤ /20).

Official published JSON ranges (GPTBot / ChatGPT-User / connectors / voice) are
egress or product-outbound — not used for split-tunnel inbound. AS401518
announces OpenAI prefixes but live chat/api hosts resolve to Cloudflare
(AS13335); AS401864 announces nothing. Stay DNS covering, do not dump CF or
egress feeds. HOSTS refreshed from OpenAI network docs 2026-12-04 (#47).
"""
import os, sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(SCRIPT_DIR, "openai.txt")
OUT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from cidr_io import write_service_lists, add_network, add_address, resolve_host, covering_prefix

HOSTS = [
    "openai.com",
    "www.openai.com",
    "api.openai.com",
    "chatgpt.com",
    "chat.openai.com",
    "auth0.openai.com",
    "auth.openai.com",
    "platform.openai.com",
    "cdn.openai.com",
    "cdn.platform.openai.com",
    "ws.chatgpt.com",
    "ios.chat.openai.com",
    "android.chat.openai.com",
    "desktop.chat.openai.com",
]


v4 = set()
v6 = set()
resolved = []
for host in HOSTS:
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
