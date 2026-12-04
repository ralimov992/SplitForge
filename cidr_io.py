#!/usr/bin/env python3
"""Shared helpers for service update scripts: dual-stack list I/O."""
import ipaddress
import json
import os
import sys
import urllib.request

# Refuse overwrite when a collected list is sharply smaller than the on-disk file.
# Partial source failures must not replace a good list with a truncated one (#49).
MIN_LIST_RATIO = 0.5


def v6_path_for(out_path):
    if out_path.endswith(".v6.txt"):
        return out_path
    if out_path.endswith(".txt"):
        return out_path[:-4] + ".v6.txt"
    return out_path + ".v6.txt"


def _existing_count(path):
    if not os.path.isfile(path):
        return 0
    n = 0
    with open(path) as f:
        for line in f:
            if line.strip() and not line.lstrip().startswith("#"):
                n += 1
    return n


def _reject_sharp_shrink(path, new_count, family):
    old = _existing_count(path)
    if old <= 0:
        return False
    if new_count >= old * MIN_LIST_RATIO:
        return False
    print(
        f"Error: {family} list shrank too sharply "
        f"({new_count} < {old} × {MIN_LIST_RATIO:g}); keeping {path}",
        file=sys.stderr,
    )
    return True


def write_service_lists(out_v4, v4, out_v6=None, v6=None):
    """Write IPv4/IPv6 CIDR lists. Skip empty sets so existing files stay intact.

    Refuses to overwrite when a non-empty new list is below MIN_LIST_RATIO of the
    existing file (exit 1, no write). Returns True if at least one file was written.
    Prints the AGENTS summary line. Exits non-zero when nothing was collected.
    """
    v4 = set(v4 or [])
    v6 = set(v6 or [])
    if out_v6 is None:
        out_v6 = v6_path_for(out_v4)

    if not v4 and not v6:
        print("Error: no ranges collected, keeping existing data", file=sys.stderr)
        sys.exit(1)

    if v4 and _reject_sharp_shrink(out_v4, len(v4), "IPv4"):
        sys.exit(1)
    if v6 and _reject_sharp_shrink(out_v6, len(v6), "IPv6"):
        sys.exit(1)

    parts = []
    if v4:
        with open(out_v4, "w") as f:
            f.write(
                "\n".join(sorted(v4, key=lambda x: ipaddress.ip_network(x))) + "\n"
            )
        parts.append(f"{out_v4}: {len(v4)} IPv4 ranges")
    if v6:
        with open(out_v6, "w") as f:
            f.write(
                "\n".join(sorted(v6, key=lambda x: ipaddress.ip_network(x))) + "\n"
            )
        parts.append(f"{out_v6}: {len(v6)} IPv6 ranges")

    print("Updated " + "; ".join(parts))
    return True


def add_network(v4, v6, cidr):
    """Parse cidr and add to the matching set. Returns True on success."""
    try:
        net = ipaddress.ip_network(cidr, strict=False)
    except ValueError:
        return False
    if net.version == 4:
        v4.add(str(net))
    else:
        v6.add(str(net))
    return True


def add_address(v4, v6, addr, covered=None):
    """Add a host address as /32 or /128 unless already covered."""
    try:
        ip = ipaddress.ip_address(addr)
    except ValueError:
        return False
    if covered is not None:
        for c in covered:
            try:
                net = c if hasattr(c, "version") else ipaddress.ip_network(c, strict=False)
            except ValueError:
                continue
            if ip.version == net.version and ip in net:
                return False
    if ip.version == 4:
        v4.add(f"{ip}/32")
    else:
        v6.add(f"{ip}/128")
    return True


def resolve_host(host, servers=("8.8.8.8", "")):
    """Resolve A and AAAA via dig. Returns list of ip_address strings."""
    import subprocess

    results = []
    for rtype in ("A", "AAAA"):
        for server in servers:
            cmd = ["dig", "+short", "+time=2", "+tries=1", rtype, host]
            if server:
                cmd.append(f"@{server}")
            try:
                r = subprocess.run(cmd, capture_output=True, text=True, timeout=8)
            except Exception:
                continue
            if r.returncode != 0 or not r.stdout.strip():
                continue
            found = False
            for line in r.stdout.splitlines():
                a = line.strip().rstrip(".")
                try:
                    results.append(str(ipaddress.ip_address(a)))
                    found = True
                except ValueError:
                    pass
            if found:
                break
    if not results:
        print(f"Warning: DNS resolution failed for {host}", file=sys.stderr)
    return results


def covering_prefix(addr, min_v4_prefix=20, min_v6_prefix=32, retries=2):
    """RIPEstat network-info covering prefix, capped by min prefix lengths.

    Retries on transport/parse failure. Warns on stderr and returns None when
    RIPEstat is unavailable or the prefix is too broad (caller falls back to /32).
    """
    url = f"https://stat.ripe.net/data/network-info/data.json?resource={addr}"
    last_err = None
    for _ in range(retries + 1):
        try:
            data = json.loads(urllib.request.urlopen(url, timeout=20).read())
            prefix = data.get("data", {}).get("prefix")
            if not prefix:
                return None
            net = ipaddress.ip_network(prefix, strict=False)
            if net.version == 4 and net.prefixlen >= min_v4_prefix:
                return str(net)
            if net.version == 6 and net.prefixlen >= min_v6_prefix:
                return str(net)
            return None
        except Exception as e:
            last_err = e
    print(
        f"Warning: RIPEstat covering prefix failed for {addr}: {last_err}",
        file=sys.stderr,
    )
    return None
