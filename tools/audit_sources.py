#!/usr/bin/env python3
"""Monthly audit of SplitForge IP-list sources (issue #51).

Read-only: never writes services/*.txt. Prints a Markdown report to stdout
(or --out). Optional --services prioritizes those names at the top of the
report (for workflow_dispatch from #52).
"""
from __future__ import annotations

import argparse
import ast
import ipaddress
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SERVICES_DIR = os.path.join(ROOT, "services")
README_PATH = os.path.join(SERVICES_DIR, "README.md")

# Same threshold as cidr_io: refuse / warn when live feed is sharply smaller
# than the on-disk list (collapsed). Live feeds that are larger than disk
# (pre-collapse AWS/GCP) always pass the size check.
MIN_LIST_RATIO = 0.5
UA = {
    "User-Agent": "SplitForge-audit/1.0 (+https://github.com/ralimov992/SplitForge)",
    "Accept": "*/*",
}
RIPE_SLEEP_SEC = 0.35
RIPE_RETRIES = 3

# Display-name / alias → folder under services/
SERVICE_ALIASES = {
    "aws": "aws",
    "gcp": "gcp",
    "cloudflare": "cloudflare",
    "cloudfront": "cloudfront",
    "fastly": "fastly",
    "akamai": "akamai",
    "bunnycdn": "bunnycdn",
    "github": "github",
    "discord": "discord",
    "telegram": "telegram",
    "azure": "azure",
    "claude": "claude",
    "claude / anthropic": "claude",
    "anthropic": "claude",
    "hugging face": "huggingface",
    "huggingface": "huggingface",
    "hetzner": "hetzner",
    "digitalocean": "digitalocean",
    "netflix": "netflix",
    "steam": "steam",
    "steam/valve": "steam",
    "zoom": "zoom",
    "wikipedia": "wikipedia",
    "wikipedia/wikimedia": "wikipedia",
    "youtube": "youtube",
    "x.com": "x_com",
    "x.com / twitter": "x_com",
    "twitter": "twitter",
    "linkedin": "linkedin",
    "dropbox": "dropbox",
    "yandex": "yandex",
    "vk": "vk",
    "max": "max",
    "alfa-bank": "alfa",
    "alfa": "alfa",
    "avito": "avito",
    "beeline": "beeline",
    "cdek": "cdek",
    "citilink": "citilink",
    "2gis": "dgis",
    "dgis": "dgis",
    "dns shop": "dns_shop",
    "gazprombank": "gazprombank",
    "gosuslugi": "gosuslugi",
    "hh": "hh",
    "ivi": "ivi",
    "lamoda": "lamoda",
    "lenta": "lenta",
    "magnit": "magnit",
    "megafon": "megafon",
    "mts": "mts",
    "m.video": "mvideo",
    "mvideo": "mvideo",
    "nspk": "nspk",
    "nspk / мир": "nspk",
    "okko": "okko",
    "ozon": "ozon",
    "почта россии": "pochta",
    "pochta": "pochta",
    "psb": "psb",
    "raiffeisen": "raiffeisen",
    "raiffeisen ru": "raiffeisen",
    "rosbank": "rosbank",
    "rostelecom": "rostelecom",
    "rutube": "rutube",
    "sber": "sber",
    "sfr": "sfr",
    "sfr / сфр": "sfr",
    "sovcombank": "sovcombank",
    "t-bank": "tbank",
    "tbank": "tbank",
    "tele2": "tele2",
    "vkusvill": "vkusvill",
    "vtb": "vtb",
    "wildberries": "wildberries",
    "x5": "x5",
    "booking": "booking",
    "booking.com": "booking",
    "openai": "openai",
    "grok": "grok",
    "openrouter": "openrouter",
    "mistral": "mistral",
    "z.ai": "z_ai",
    "z_ai": "z_ai",
    "minimax": "minimax",
    "qwen": "qwen",
    "kimi": "kimi",
    "exa": "exa",
    "rutracker": "rutracker",
    "perplexity": "perplexity",
    "wink": "wink",
    "deepseek": "deepseek",
    "spotify": "spotify",
    "docker hub": "dockerhub",
    "dockerhub": "dockerhub",
    "gemini": "gemini",
    "github copilot": "copilot",
    "copilot": "copilot",
    "cursor": "cursor",
    "reddit": "reddit",
    "gitlab": "gitlab",
    "airbnb": "airbnb",
    "facebook": "facebook",
    "instagram": "instagram",
    "whatsapp": "whatsapp",
    "twitch": "twitch",
}

# Substrings that must appear in RIPEstat as-overview holder (case-insensitive).
# Sourced from docs/audit/48-asn-ownership.md + services/README.md (2026-12-04).
EXPECTED_HOLDERS = {
    "AS15632": ["alfa-bank", "alfa"],
    "AS201012": ["avito"],
    "AS16345": ["vimpelcom", "bee"],
    "AS29125": ["vimpelcom", "tatint"],
    "AS57363": ["cdnvideo"],
    "AS42524": ["cdek"],
    "AS202250": ["cdek"],
    "AS210787": ["cdek"],
    "AS212211": ["cdek"],
    "AS212214": ["cdek"],
    "AS206904": ["citilink"],
    "AS197482": ["dgis", "doublegis"],
    "AS14061": ["digitalocean"],
    "AS393406": ["digitalocean"],
    "AS46652": ["digitalocean", "serverstack"],
    "AS57898": ["dns"],
    "AS35022": ["gazprombank"],
    "AS48033": ["gazprombank"],
    "AS51536": ["gazprombank"],
    "AS196747": ["electronic-government", "rostelecom", "gosuslugi"],
    "AS24940": ["hetzner"],
    "AS213230": ["hetzner"],
    "AS47724": ["headhunter", "hh"],
    "AS59601": ["headhunter", "hh"],
    "AS57629": ["ivi"],
    "AS57906": ["lamoda", "kupishoes"],
    "AS49012": ["lenta"],
    "AS201394": ["lenta"],
    "AS57319": ["tander", "magnit"],
    "AS31133": ["megafon"],
    "AS25159": ["megafon"],
    "AS60490": ["mts"],
    "AS52047": ["m-video", "mvm", "mvideo"],
    "AS2906": ["netflix"],
    "AS40027": ["netflix"],
    "AS55095": ["netflix", "nflx"],
    "AS21292": ["nspk"],
    "AS50339": ["nspk"],
    "AS41187": ["nspk"],
    "AS211609": ["okko"],
    "AS44386": ["ozon"],
    "AS49002": ["ruspost", "post", "pochta"],
    "AS42231": ["promsvyaz", "psb"],
    "AS42554": ["promsvyaz", "psb"],
    "AS42758": ["promsvyaz", "psb"],
    "AS43095": ["promsvyaz", "psb"],
    "AS31174": ["raiffeisen"],
    "AS12686": ["tbank", "rosbank", "tb"],
    "AS8342": ["rtcomm", "rostelecom"],
    "AS34879": ["cct", "ngenix"],
    "AS207353": ["ruform", "rutube"],
    "AS35237": ["sber"],
    "AS33844": ["sber"],
    "AS43396": ["sber"],
    "AS44408": ["sber"],
    "AS45000": ["sber"],
    "AS47457": ["sber"],
    "AS48826": ["sber"],
    "AS58112": ["sber"],
    "AS60122": ["sber"],
    "AS205161": ["sber"],
    "AS34851": ["pension", "social", "sfr"],
    "AS199922": ["pension", "social", "sfr"],
    "AS197258": ["sovkom", "sovcombank"],
    "AS209973": ["sovkom", "sovcombank"],
    "AS51136": ["sovkom", "sovcombank"],
    "AS199463": ["sovkom", "sovcombank"],
    "AS34155": ["sovkom", "sovcombank"],
    "AS34336": ["sovkom", "sovcombank"],
    "AS43600": ["sovkom", "sovcombank"],
    "AS44165": ["sovkom", "sovcombank"],
    "AS49241": ["sovkom", "sovcombank"],
    "AS32590": ["valve"],
    "AS43399": ["tbank", "tb"],
    "AS28712": ["tbank", "tb"],
    "AS12958": ["t2", "tele2", "mobile"],
    "AS15378": ["t2", "tele2", "mobile"],
    "AS34287": ["t2", "tele2", "mobile"],
    "AS41330": ["t2", "tele2", "mobile"],
    "AS41592": ["t2", "tele2", "mobile"],
    "AS42437": ["t2", "tele2", "mobile"],
    "AS48092": ["t2", "tele2", "mobile"],
    "AS48190": ["t2", "tele2", "mobile"],
    "AS62041": ["telegram"],
    "AS59930": ["telegram"],
    "AS44907": ["telegram"],
    "AS211157": ["telegram"],
    "AS47764": ["vk", "mail"],
    "AS47541": ["vk"],
    "AS47542": ["vk"],
    "AS28709": ["vk"],
    "AS213506": ["vkusvill"],
    "AS24823": ["vtb"],
    "AS41551": ["vtb"],
    "AS60702": ["vtb"],
    "AS41226": ["vtb"],
    "AS41430": ["vtb"],
    "AS34662": ["vtb"],
    "AS45003": ["vtb"],
    "AS51418": ["vtb"],
    "AS216062": ["vtb"],
    "AS14907": ["wikimedia", "wikipedia"],
    "AS57073": ["wildberries"],
    "AS49053": ["wildberries"],
    "AS201512": ["wildberries"],
    "AS213105": ["wildberries"],
    "AS201513": ["wildberries"],
    "AS211517": ["wildberries"],
    "AS215070": ["wildberries"],
    "AS44704": ["x5", "perekrestok"],
    "AS198027": ["x5", "perekrestok"],
    "AS13238": ["yandex"],
    "AS30103": ["zoom"],
    "AS36040": ["youtube", "google"],
    "AS13414": ["twitter", "x corp", "x-corp"],
    "AS14413": ["linkedin"],
    "AS19679": ["dropbox"],
    "AS43996": ["booking"],
    "AS202196": ["booking"],
    "AS20940": ["akamai"],
    "AS16625": ["akamai"],
    "AS399358": ["anthropic"],
    "AS32934": ["facebook", "meta"],
    "AS54115": ["facebook", "meta"],
}

# L1 docs pages that are not machine-parsed IP feeds (manual checklist).
DOCS_ONLY_L1 = {
    "claude": {
        "url": "https://platform.claude.com/docs/en/api/ip-addresses",
        "note": "Docs → hardcoded KNOWN; HTML не парсится скриптом",
    },
    "gitlab": {
        "url": "https://docs.gitlab.com/user/gitlab_com/",
        "note": "Docs → KNOWN + DNS; IP ranges в docs, не live JSON",
    },
}

# Doc / research links for L3 manual review (#47).
DNS_DOC_LINKS = {
    "openai": "https://platform.openai.com/docs/actions/production",
    "grok": "https://cursor.com/docs/enterprise/network-configuration",
    "openrouter": "https://openrouter.ai/docs",
    "mistral": "https://docs.mistral.ai/",
    "z_ai": "https://docs.z.ai/",
    "minimax": "https://www.minimax.io/",
    "qwen": "https://qwen.ai/",
    "kimi": "https://www.kimi.com/",
    "exa": "https://docs.exa.ai/",
    "rutracker": "https://rutracker.org/",
    "perplexity": "https://docs.perplexity.ai/",
    "wink": "https://wink.ru/",
    "deepseek": "https://api-docs.deepseek.com/",
    "spotify": "https://developer.spotify.com/documentation/web-api",
    "dockerhub": "https://docs.docker.com/desktop/setup/allow-list/",
    "gemini": "https://ai.google.dev/",
    "copilot": "https://docs.github.com/en/copilot",
    "cursor": "https://cursor.com/docs/enterprise/network-configuration",
    "reddit": "https://www.redditinc.com/",
    "airbnb": "https://www.airbnb.com/",
    "discord": "https://cdn.discordapp.com/ipranges/discord.json",
    "gitlab": "https://docs.gitlab.com/user/gitlab_com/",
}


def folder_name(label):
    key = re.sub(r"\s+", " ", label.strip().lower())
    if key in SERVICE_ALIASES:
        return SERVICE_ALIASES[key]
    slug = re.sub(r"[^a-z0-9]+", "_", key).strip("_")
    if os.path.isdir(os.path.join(SERVICES_DIR, slug)):
        return slug
    return None


def split_md_row(line):
    """Split a Markdown table row on |, ignoring pipes inside `code` spans."""
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    cells = []
    buf = []
    in_code = False
    for ch in line:
        if ch == "`":
            in_code = not in_code
            buf.append(ch)
            continue
        if ch == "|" and not in_code:
            cells.append("".join(buf).strip())
            buf = []
            continue
        buf.append(ch)
    cells.append("".join(buf).strip())
    return cells


def list_service_dirs():
    out = []
    for name in sorted(os.listdir(SERVICES_DIR)):
        path = os.path.join(SERVICES_DIR, name)
        script = os.path.join(path, f"{name}_update.py")
        if os.path.isdir(path) and os.path.isfile(script):
            out.append(name)
    return out


def count_disk_cidrs(service):
    total = 0
    for fname in (f"{service}.txt", f"{service}.v6.txt"):
        path = os.path.join(SERVICES_DIR, service, fname)
        if not os.path.isfile(path):
            continue
        with open(path) as f:
            for line in f:
                s = line.strip()
                if not s or s.lstrip().startswith("#"):
                    continue
                try:
                    ipaddress.ip_network(s, strict=False)
                    total += 1
                except ValueError:
                    pass
    return total


def http_get(url, timeout=30):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        status = getattr(resp, "status", 200)
        body = resp.read()
        return status, body


def http_get_retry(url, timeout=30, retries=RIPE_RETRIES):
    last = None
    for attempt in range(retries + 1):
        try:
            return http_get(url, timeout=timeout)
        except Exception as e:
            last = e
            if attempt < retries:
                time.sleep(1.5 * (attempt + 1))
    raise last


def parse_cidr_lines(text):
    nets = []
    for line in text.splitlines():
        s = line.strip()
        if not s or s.lstrip().startswith("#"):
            continue
        try:
            nets.append(str(ipaddress.ip_network(s, strict=False)))
        except ValueError:
            continue
    return nets


def sharp_drop(live_count, disk_count):
    if disk_count <= 0 or live_count <= 0:
        return False
    return live_count < disk_count * MIN_LIST_RATIO


# --- Official feed parsers (live machine-readable sources) ---

def feed_aws(_service):
    status, body = http_get("https://ip-ranges.amazonaws.com/ip-ranges.json")
    data = json.loads(body)
    n = 0
    for e in data.get("prefixes", []):
        if "ip_prefix" in e:
            n += 1
    for e in data.get("ipv6_prefixes", []):
        if "ipv6_prefix" in e:
            n += 1
    return status, n, "https://ip-ranges.amazonaws.com/ip-ranges.json"


def feed_gcp(_service):
    url = "https://www.gstatic.com/ipranges/cloud.json"
    status, body = http_get(url)
    data = json.loads(body)
    n = 0
    for e in data.get("prefixes", []):
        if e.get("ipv4Prefix") or e.get("ipv6Prefix"):
            n += 1
    return status, n, url


def feed_cloudflare(_service):
    total = 0
    urls = (
        "https://www.cloudflare.com/ips-v4",
        "https://www.cloudflare.com/ips-v6",
    )
    last_status = 200
    for url in urls:
        status, body = http_get(url)
        last_status = status
        total += len(parse_cidr_lines(body.decode("utf-8", errors="replace")))
    return last_status, total, " + ".join(urls)


def feed_cloudfront(_service):
    url = "https://ip-ranges.amazonaws.com/ip-ranges.json"
    status, body = http_get(url)
    data = json.loads(body)
    n = 0
    for e in data.get("prefixes", []):
        if e.get("service") == "CLOUDFRONT" and e.get("ip_prefix"):
            n += 1
    for e in data.get("ipv6_prefixes", []):
        if e.get("service") == "CLOUDFRONT" and e.get("ipv6_prefix"):
            n += 1
    return status, n, url + " (service=CLOUDFRONT)"


def feed_fastly(_service):
    url = "https://api.fastly.com/public-ip-list"
    status, body = http_get(url)
    data = json.loads(body)
    n = len(data.get("addresses") or []) + len(data.get("ipv6_addresses") or [])
    return status, n, url


def feed_bunnycdn(_service):
    urls = (
        "https://bunnycdn.com/api/system/edgeserverlist",
        "https://bunnycdn.com/api/system/edgeserverlist/IPv6",
    )
    total = 0
    last_status = 200
    for url in urls:
        status, body = http_get(url)
        last_status = status
        data = json.loads(body)
        if not isinstance(data, list):
            raise ValueError(f"expected JSON array from {url}")
        total += len(data)
    return last_status, total, " + ".join(urls)


def feed_akamai(_service):
    urls = (
        "https://techdocs.akamai.com/property-manager/pdfs/akamai_ipv4_CIDRs.txt",
        "https://techdocs.akamai.com/property-manager/pdfs/akamai_ipv6_CIDRs.txt",
    )
    total = 0
    last_status = 200
    for url in urls:
        status, body = http_get(url)
        last_status = status
        total += len(parse_cidr_lines(body.decode("utf-8", errors="replace")))
    return last_status, total, " + ".join(urls)


def feed_github(_service):
    url = "https://api.github.com/meta"
    status, body = http_get(url)
    data = json.loads(body)
    keys = [
        "api", "web", "git", "hooks", "pages", "importer",
        "github_enterprise_importer",
    ]
    n = 0
    for key in keys:
        for cidr in data.get(key, []) or []:
            try:
                ipaddress.ip_network(cidr, strict=False)
                n += 1
            except ValueError:
                pass
    return status, n, url


def feed_discord(_service):
    url = "https://cdn.discordapp.com/ipranges/discord.json"
    status, body = http_get(url)
    data = json.loads(body)
    n = 0
    for p in data.get("prefixes", []) or []:
        for key in ("ipv4Prefix", "ipv6Prefix"):
            cidr = p.get(key)
            if not cidr:
                continue
            try:
                ipaddress.ip_network(cidr, strict=False)
                n += 1
            except ValueError:
                pass
    return status, n, url


def feed_telegram(_service):
    url = "https://core.telegram.org/resources/cidr.txt"
    status, body = http_get(url)
    n = len(parse_cidr_lines(body.decode("utf-8", errors="replace")))
    return status, n, url


def feed_azure(_service):
    details = "https://www.microsoft.com/en-us/download/details.aspx?id=56519"
    status, html = http_get(details)
    m = re.search(
        r'https://download\.microsoft\.com/download/[^"\\\s]+ServiceTags_Public[^"\\\s]*\.json',
        html.decode("utf-8", errors="replace"),
        re.IGNORECASE,
    )
    if not m:
        raise RuntimeError(f"ServiceTags_Public JSON URL not found on {details}")
    json_url = m.group(0)
    status2, body = http_get(json_url, timeout=60)
    data = json.loads(body)
    n = 0
    for entry in data.get("values", []) or []:
        for cidr in entry.get("properties", {}).get("addressPrefixes", []) or []:
            try:
                ipaddress.ip_network(cidr, strict=False)
                n += 1
            except ValueError:
                pass
    return status2 or status, n, json_url


def feed_huggingface(_service):
    url = "https://huggingface.co/.well-known/meta.json"
    status, body = http_get(url)
    data = json.loads(body)
    n = 0
    for family_ips in (data.get("cdnIps") or {}).values():
        for ip in family_ips or []:
            try:
                ipaddress.ip_address(str(ip))
                n += 1
            except ValueError:
                pass
    return status, n, url


OFFICIAL_FEEDS = {
    "aws": feed_aws,
    "gcp": feed_gcp,
    "cloudflare": feed_cloudflare,
    "cloudfront": feed_cloudfront,
    "fastly": feed_fastly,
    "bunnycdn": feed_bunnycdn,
    "akamai": feed_akamai,
    "github": feed_github,
    "discord": feed_discord,
    "telegram": feed_telegram,
    "azure": feed_azure,
    "huggingface": feed_huggingface,
}


def extract_asns_from_script(path):
    """Return ASNx strings from ASNS = [...] and announced-prefixes URLs."""
    asns = set()
    try:
        with open(path, encoding="utf-8") as f:
            src = f.read()
    except OSError:
        return asns
    try:
        tree = ast.parse(src)
    except SyntaxError:
        tree = None
    if tree is not None:
        for node in ast.walk(tree):
            if not isinstance(node, ast.Assign):
                continue
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "ASNS":
                    try:
                        value = ast.literal_eval(node.value)
                    except Exception:
                        value = None
                    if isinstance(value, (list, tuple)):
                        for item in value:
                            if isinstance(item, str) and re.fullmatch(r"AS\d+", item):
                                asns.add(item)
    for m in re.finditer(
        r"announced-prefixes/data\.json\?resource=(AS\d+)", src
    ):
        asns.add(m.group(1))
    for m in re.finditer(r"\bAS(\d{2,6})\b", src):
        # Only keep ASNs that appear next to RIPEstat / ASNS usage context
        # via the ASNS list or resource= above; skip bare comments unless
        # already collected. Extra: Meta static seeds mention AS in comments
        # without ASNS — pick AS32934/54115 from facebook family only.
        pass
    return asns


def discover_script_asns():
    """Map service → set(ASN…) from update scripts."""
    mapping = {}
    for service in list_service_dirs():
        script = os.path.join(SERVICES_DIR, service, f"{service}_update.py")
        asns = extract_asns_from_script(script)
        # Meta hybrids keep ASN only in comments / static seeds.
        if service in ("facebook", "instagram", "whatsapp"):
            asns.update({"AS32934", "AS54115"})
        if service == "claude":
            asns.add("AS399358")
        if asns:
            mapping[service] = sorted(asns, key=lambda a: int(a[2:]))
    return mapping


def parse_readme_tables():
    """Return (l3_rows, readme_asns) from services/README.md."""
    with open(README_PATH, encoding="utf-8") as f:
        text = f.read()
    l3 = []
    in_l3 = False
    for line in text.splitlines():
        if line.startswith("### Уровень 3"):
            in_l3 = True
            continue
        if in_l3 and line.startswith("### "):
            break
        if not in_l3:
            continue
        if not line.startswith("|"):
            continue
        cells = split_md_row(line)
        if len(cells) < 3:
            continue
        if cells[0].lower() in ("сервис", "---") or set(cells[0]) <= {"-"}:
            continue
        svc = folder_name(cells[0])
        if not svc:
            continue
        l3.append(
            {
                "service": svc,
                "label": cells[0],
                "hosting": cells[1],
                "domains": cells[2],
            }
        )
    readme_asns = {}
    in_l2 = False
    for line in text.splitlines():
        if line.startswith("### Уровень 2"):
            in_l2 = True
            continue
        if in_l2 and line.startswith("### "):
            break
        if not in_l2 or not line.startswith("|"):
            continue
        cells = split_md_row(line)
        if len(cells) < 2:
            continue
        if cells[0].lower() in ("сервис", "---") or set(cells[0]) <= {"-"}:
            continue
        svc = folder_name(cells[0])
        if not svc:
            continue
        found = re.findall(r"AS\d+", cells[1])
        if found:
            readme_asns.setdefault(svc, set()).update(found)
    return l3, readme_asns


def ripe_get(path_query):
    url = f"https://stat.ripe.net/data/{path_query}"
    time.sleep(RIPE_SLEEP_SEC)
    status, body = http_get_retry(url, timeout=25)
    data = json.loads(body)
    return status, data, url


def check_asn(asn):
    """Return dict with prefix_count, holder, errors/warnings lists."""
    result = {
        "asn": asn,
        "prefix_count": None,
        "holder": None,
        "errors": [],
        "warnings": [],
    }
    try:
        _status, data, url = ripe_get(
            f"announced-prefixes/data.json?resource={asn}"
        )
        prefixes = data.get("data", {}).get("prefixes") or []
        result["prefix_count"] = len(prefixes)
        if len(prefixes) < 1:
            result["errors"].append(
                f"{asn}: RIPEstat announced-prefixes пуст (0) — {url}"
            )
    except Exception as e:
        result["errors"].append(f"{asn}: RIPEstat announced-prefixes failed: {e}")

    try:
        _status, data, url = ripe_get(f"as-overview/data.json?resource={asn}")
        holder = data.get("data", {}).get("holder") or ""
        result["holder"] = holder
        expected = EXPECTED_HOLDERS.get(asn)
        if expected and holder:
            low = holder.lower()
            if not any(tok in low for tok in expected):
                result["warnings"].append(
                    f"{asn}: holder «{holder}» не содержит ожидаемых "
                    f"маркеров {expected} (возможная смена владельца) — {url}"
                )
        elif expected and not holder:
            result["warnings"].append(
                f"{asn}: as-overview без holder — {url}"
            )
    except Exception as e:
        result["warnings"].append(f"{asn}: RIPEstat as-overview failed: {e}")
    return result


def check_official(service, broken_url=None):
    """Return finding dict for one official feed service."""
    finding = {
        "service": service,
        "errors": [],
        "warnings": [],
        "ok": [],
    }
    fn = OFFICIAL_FEEDS.get(service)
    if not fn:
        finding["warnings"].append(f"{service}: нет live-парсера фида в аудите")
        return finding
    if broken_url and service == broken_url:
        finding["errors"].append(
            f"{service}: HTTP 404 — https://example.invalid/broken (test hook)"
        )
        return finding
    try:
        status, count, url = fn(service)
        if status != 200:
            finding["errors"].append(
                f"{service}: HTTP {status} для {url}"
            )
        elif count < 1:
            finding["errors"].append(
                f"{service}: фид парсится, но 0 префиксов — {url}"
            )
        else:
            disk = count_disk_cidrs(service)
            if sharp_drop(count, disk):
                finding["errors"].append(
                    f"{service}: резкое сокращение фида "
                    f"({count} live vs {disk} на диске, "
                    f"порог {MIN_LIST_RATIO:g}) — {url}"
                )
            else:
                finding["ok"].append(
                    f"{service}: OK HTTP {status}, {count} префиксов "
                    f"(диск {disk}) — {url}"
                )
    except urllib.error.HTTPError as e:
        finding["errors"].append(
            f"{service}: HTTP {e.code} — {e.geturl() or 'feed'}"
        )
    except Exception as e:
        finding["errors"].append(f"{service}: ошибка фида: {e}")
    return finding


def prioritize(names, priority):
    """Stable: priority services first (preserving order), then the rest."""
    seen = set()
    out = []
    for p in priority:
        if p in names and p not in seen:
            out.append(p)
            seen.add(p)
    for n in names:
        if n not in seen:
            out.append(n)
            seen.add(n)
    return out


def build_report(priority_services=None, broken_url=None):
    priority_services = priority_services or []
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    month = datetime.now(timezone.utc).strftime("%Y-%m")

    errors = []
    warnings = []
    manual = []
    ok_notes = []

    l3_rows, readme_asns = parse_readme_tables()
    script_asns = discover_script_asns()

    # Merge ASN maps
    all_asn_services = sorted(set(script_asns) | set(readme_asns))
    asn_map = {}
    for svc in all_asn_services:
        asn_map[svc] = sorted(
            set(script_asns.get(svc, [])) | set(readme_asns.get(svc, [])),
            key=lambda a: int(a[2:]),
        )

    official_services = prioritize(sorted(OFFICIAL_FEEDS), priority_services)
    asn_services = prioritize(all_asn_services, priority_services)
    l3_services = prioritize([r["service"] for r in l3_rows], priority_services)
    l3_by_name = {r["service"]: r for r in l3_rows}

    if priority_services:
        unknown = [s for s in priority_services if s not in list_service_dirs()]
        for s in unknown:
            warnings.append(f"priority: неизвестный сервис «{s}» в input services")

    # 1) Official feeds
    for service in official_services:
        finding = check_official(service, broken_url=broken_url)
        errors.extend(finding["errors"])
        warnings.extend(finding["warnings"])
        ok_notes.extend(finding["ok"])

    for service, meta in DOCS_ONLY_L1.items():
        manual.append(
            {
                "service": service,
                "text": (
                    f"- [ ] **{service}** (L1 docs-only): проверить "
                    f"[{meta['url']}]({meta['url']}) — {meta['note']}"
                ),
            }
        )

    # 2) ASN / RIPEstat
    checked_asn = set()
    for service in asn_services:
        for asn in asn_map.get(service, []):
            if asn in checked_asn:
                continue
            checked_asn.add(asn)
            result = check_asn(asn)
            prefix = f"**{service}** / {asn}"
            for e in result["errors"]:
                errors.append(f"{prefix}: {e}")
            for w in result["warnings"]:
                warnings.append(f"{prefix}: {w}")
            if result["prefix_count"] and not result["errors"]:
                holder = result["holder"] or "?"
                ok_notes.append(
                    f"{service} / {asn}: {result['prefix_count']} prefixes, "
                    f"holder «{holder}»"
                )

    # 3) DNS L3 checklist
    for service in l3_services:
        row = l3_by_name.get(service) or {
            "service": service,
            "hosting": "?",
            "domains": "?",
            "label": service,
        }
        link = DNS_DOC_LINKS.get(service)
        link_md = f" — [docs]({link})" if link else ""
        audit47 = "docs/audit/47-dns-l3-sources.md"
        manual.append(
            {
                "service": service,
                "text": (
                    f"- [ ] **{service}** ({row['hosting']}): {row['domains']}"
                    f"{link_md}. Сверить, не появился ли официальный IP-фид / "
                    f"свой ASN (см. [{audit47}]({audit47}))."
                ),
            }
        )

    # Compose markdown
    lines = []
    lines.append(f"# Аудит источников {month}")
    lines.append("")
    lines.append(f"_Сгенерировано `tools/audit_sources.py` — {now}_.")
    lines.append("")
    lines.append(
        "Проверки: (1) официальные фиды HTTP/парсинг/резкое сокращение; "
        "(2) ASN RIPEstat announced-prefixes + holder; "
        "(3) чек-лист DNS L3. Размер on-disk списков здесь не аудится "
        "(это #52)."
    )
    lines.append("")

    if priority_services:
        lines.append("## Приоритетные сервисы (input)")
        lines.append("")
        joined = ", ".join(priority_services)
        lines.append(
            f"Запущено с input `services={joined}` — "
            "соответствующие пункты ниже идут первыми."
        )
        lines.append("")
        for s in priority_services:
            bits = []
            if s in OFFICIAL_FEEDS:
                bits.append("L1 feed")
            if s in asn_map:
                bits.append("ASN " + ", ".join(asn_map[s]))
            if s in l3_by_name:
                bits.append("L3 DNS")
            if s in DOCS_ONLY_L1:
                bits.append("L1 docs-only")
            lines.append(f"- **{s}**: {', '.join(bits) or 'нет классификации'}")
        lines.append("")

    lines.append("## Ошибки")
    lines.append("")
    if errors:
        for e in errors:
            lines.append(f"- {e}")
    else:
        lines.append("_Нет._")
    lines.append("")

    lines.append("## Предупреждения")
    lines.append("")
    if warnings:
        for w in warnings:
            lines.append(f"- {w}")
    else:
        lines.append("_Нет._")
    lines.append("")

    lines.append("## Ручная проверка")
    lines.append("")
    lines.append(
        "DNS-сервисы (уровень 3): автоматически надёжно обнаружить новый "
        "официальный список нельзя. Пройти чек-лист:"
    )
    lines.append("")
    # Keep priority services first in manual section
    manual_sorted = prioritize(
        [m["service"] for m in manual], priority_services
    )
    manual_by = {}
    for m in manual:
        manual_by.setdefault(m["service"], []).append(m["text"])
    for svc in manual_sorted:
        for text in manual_by.get(svc, []):
            lines.append(text)
    lines.append("")

    if ok_notes:
        lines.append("<details>")
        lines.append("<summary>Успешные автопроверки (справка)</summary>")
        lines.append("")
        for note in ok_notes:
            lines.append(f"- {note}")
        lines.append("")
        lines.append("</details>")
        lines.append("")

    return "\n".join(lines), {
        "month": month,
        "errors": errors,
        "warnings": warnings,
        "manual": manual,
        "ok": ok_notes,
    }


def parse_args(argv):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--services",
        default="",
        help="Comma-separated service folders to prioritize in the report",
    )
    p.add_argument(
        "--out",
        default="",
        help="Write Markdown report to this path (also printed to stdout)",
    )
    p.add_argument(
        "--broken-url-service",
        default="",
        help="Test hook: treat this official feed as HTTP 404",
    )
    return p.parse_args(argv)


def main(argv=None):
    args = parse_args(argv if argv is not None else sys.argv[1:])
    priority = [
        s.strip() for s in args.services.split(",") if s.strip()
    ]
    report, meta = build_report(
        priority_services=priority,
        broken_url=args.broken_url_service or None,
    )
    if args.out:
        parent = os.path.dirname(os.path.abspath(args.out))
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(report)
            if not report.endswith("\n"):
                f.write("\n")
    sys.stdout.write(report)
    if not report.endswith("\n"):
        sys.stdout.write("\n")
    # Non-zero only on hard tool failure; findings always produce an issue.
    return 0 if meta is not None else 1


if __name__ == "__main__":
    sys.exit(main())
