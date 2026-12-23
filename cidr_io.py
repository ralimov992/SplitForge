#!/usr/bin/env python3
"""Shared helpers for service update scripts: dual-stack list I/O."""
import ipaddress
import json
import os
import sys
import time
import urllib.request

# Refuse overwrite when a collected list is sharply smaller than the on-disk file.
# Partial source failures must not replace a good list with a truncated one (#49).
MIN_LIST_RATIO = 0.5

# Per-service exceptions, shared with tools/detect_list_shrink.py.
# airbnb is DNS-only and its answer swings between 5 and 15 addresses (#89).
SERVICE_MIN_LIST_RATIO = {"airbnb": 0.25}

RIPESTAT_URL = "https://stat.ripe.net/data/{endpoint}/data.json?resource={resource}"
RIPESTAT_RETRY_PAUSE = 5  # seconds, multiplied by the attempt number


def v6_path_for(out_path):
    if out_path.endswith(".v6.txt"):
        return out_path
    if out_path.endswith(".txt"):
        return out_path[:-4] + ".v6.txt"
    return out_path + ".v6.txt"


def _parse_networks(cidrs):
    nets = []
    for c in cidrs:
        try:
            nets.append(ipaddress.ip_network(c, strict=False))
        except ValueError:
            continue
    return nets


def _existing_networks(path):
    if not os.path.isfile(path):
        return []
    nets = []
    with open(path) as f:
        for line in f:
            s = line.strip()
            if not s or s.lstrip().startswith("#"):
                continue
            try:
                nets.append(ipaddress.ip_network(s, strict=False))
            except ValueError:
                continue
    return nets


def _reject_sharp_shrink(path, new_cidrs, family, min_ratio=MIN_LIST_RATIO):
    """Refuse when the new list is sharply smaller than the old one.

    Two dimensions, both after collapse: number of networks and address
    space. Each trips only if it fell below min_ratio *and* more than
    1 - min_ratio of the old list is no longer covered. So collapsing,
    merging /32s into a covering prefix and DNS rotation pass, while lost
    DNS /32s next to big static prefixes or a wide prefix replaced by a
    narrow one are refused."""
    old_nets = list(ipaddress.collapse_addresses(_existing_networks(path)))
    if not old_nets:
        return False
    new_nets = list(ipaddress.collapse_addresses(_parse_networks(new_cidrs)))
    lost_lines = 0
    lost_cov = 0
    for o in old_nets:
        if any(o.subnet_of(n) for n in new_nets if n.version == o.version):
            continue
        lost_lines += 1
        remaining = [o]
        for n in new_nets:
            if n.version != o.version:
                continue
            nxt = []
            for r in remaining:
                if r.overlaps(n):
                    if n.subnet_of(r):
                        nxt.extend(r.address_exclude(n))
                else:
                    nxt.append(r)
            remaining = nxt
        lost_cov += sum(r.num_addresses for r in remaining)
    old_cov = sum(o.num_addresses for o in old_nets)
    new_cov = sum(n.num_addresses for n in new_nets)
    max_loss = 1 - min_ratio
    # A dimension trips only when it both shrank and lost old networks:
    # DNS rotation (same size, new IPs) and consolidation (fewer lines,
    # nothing lost) both pass.
    # The line check also needs the address space not to have grown: CDN
    # edges (e.g. CloudFront IPv6 for huggingface) rotate into fewer, wider
    # prefixes, which is not a loss.
    lines_bad = (len(new_nets) < len(old_nets) * min_ratio
                 and lost_lines > len(old_nets) * max_loss
                 and new_cov < old_cov)
    cov_bad = (new_cov < old_cov * min_ratio
               and lost_cov > old_cov * max_loss)
    if not lines_bad and not cov_bad:
        return False
    print(
        f"Error: {family} list shrank too sharply "
        f"(networks {len(new_nets)}/{len(old_nets)}, lost {lost_lines}; "
        f"addresses {new_cov}/{old_cov}, lost {lost_cov}; "
        f"min ratio {min_ratio:g}); keeping {path}",
        file=sys.stderr,
    )
    return True


def _collapse(cidrs):
    """Collapse overlapping/adjacent prefixes; same coverage, fewer lines."""
    nets = []
    for c in cidrs:
        try:
            nets.append(ipaddress.ip_network(c, strict=False))
        except ValueError:
            continue
    if not nets:
        return []
    return [str(n) for n in ipaddress.collapse_addresses(nets)]


def write_service_lists(out_v4, v4, out_v6=None, v6=None, min_ratio=MIN_LIST_RATIO):
    """Write IPv4/IPv6 CIDR lists after collapsing overlaps.

    Empty IPv4 or IPv6 keeps the existing file of that family (a stale
    ``.v6.txt`` is reported on stderr, not deleted). Refuses to overwrite when
    a non-empty new list's collapsed line count or coverage is below min_ratio of the
    existing file (exit 1, no write). Returns True if at least one file was
    written. Prints the AGENTS summary line. Exits
    non-zero when nothing was collected.
    """
    v4 = _collapse(v4 or [])
    v6 = _collapse(v6 or [])
    if out_v6 is None:
        out_v6 = v6_path_for(out_v4)

    if not v4 and not v6:
        print("Error: no ranges collected, keeping existing data", file=sys.stderr)
        sys.exit(1)

    if v4 and _reject_sharp_shrink(out_v4, v4, "IPv4", min_ratio):
        sys.exit(1)
    if v6 and _reject_sharp_shrink(out_v6, v6, "IPv6", min_ratio):
        sys.exit(1)

    parts = []
    wrote_v4 = False
    if v4:
        with open(out_v4, "w") as f:
            f.write(
                "\n".join(sorted(v4, key=lambda x: ipaddress.ip_network(x))) + "\n"
            )
        parts.append(f"{out_v4}: {len(v4)} IPv4 ranges")
        wrote_v4 = True
    if v6:
        with open(out_v6, "w") as f:
            f.write(
                "\n".join(sorted(v6, key=lambda x: ipaddress.ip_network(x))) + "\n"
            )
        parts.append(f"{out_v6}: {len(v6)} IPv6 ranges")
    elif wrote_v4 and os.path.isfile(out_v6):
        # No IPv6 this run: keep the file (a failed AAAA lookup must not wipe it,
        # same rule as #49; an outdated IPv6 entry is harmless, a missing one is not).
        print(f"Warning: no IPv6 collected, keeping existing {out_v6}", file=sys.stderr)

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


def ripestat(endpoint, resource, timeout=30, retries=2):
    """RIPEstat ``data`` object. Logs every failed attempt, raises after the last."""
    url = RIPESTAT_URL.format(endpoint=endpoint, resource=resource)
    attempts = retries + 1
    for attempt in range(1, attempts + 1):
        try:
            with urllib.request.urlopen(url, timeout=timeout) as resp:
                body = json.loads(resp.read())
            data = body.get("data") if isinstance(body, dict) else None
            if not isinstance(data, dict) or body.get("status", "ok") != "ok":
                raise ValueError("unexpected RIPEstat response")
            return data
        except Exception as e:
            print(
                f"Warning: RIPEstat {endpoint} {resource} attempt "
                f"{attempt}/{attempts} failed: {type(e).__name__}: {e}",
                file=sys.stderr,
            )
            if attempt == attempts:
                raise
            time.sleep(RIPESTAT_RETRY_PAUSE * attempt)


def fetch_asn_prefixes(asn, timeout=30, retries=2):
    """Prefixes announced by an ASN. An empty list is a valid answer (silent ASN)."""
    prefixes = ripestat("announced-prefixes", asn, timeout, retries).get("prefixes")
    if not isinstance(prefixes, list):
        raise ValueError(f"no prefix list in RIPEstat response for {asn}")
    return [p["prefix"] for p in prefixes if p.get("prefix")]


def collect_asn_prefixes(v4, v6, asns, timeout=30):
    """Add the prefixes of every ASN, or exit 1 if any ASN stays unavailable.

    Exiting before the write keeps both list files as they are: a list missing
    one ASN can be too small a loss for the shrink guard to notice (#89).
    """
    for asn in asns:
        try:
            prefixes = fetch_asn_prefixes(asn, timeout=timeout)
        except Exception as e:
            print(
                f"Error: RIPEstat {asn} unavailable ({type(e).__name__}: {e}), "
                "keeping existing data",
                file=sys.stderr,
            )
            sys.exit(1)
        for prefix in prefixes:
            add_network(v4, v6, prefix)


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


def covering_prefix(addr, min_v4_prefix=20, min_v6_prefix=48, retries=2):
    """RIPEstat network-info covering prefix, capped by min prefix lengths.

    IPv4 defaults to ≤ /20, IPv6 to ≤ /48. Retries on transport/parse failure.
    Warns on stderr and returns None when RIPEstat is unavailable or the prefix
    is too broad (caller falls back to /32 or /128).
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
