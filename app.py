import ipaddress
import os
import time
from collections import deque
from datetime import datetime

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from validators import validate_cidr
from formatters import format_cidrs, CONTENT_TYPES, FILE_EXTENSIONS

app = FastAPI(title="SplitForge")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SERVICES_DIR = os.path.join(BASE_DIR, "services")

LABEL_OVERRIDES = {
    "aws": "AWS",
    "gcp": "Google",
    "digitalocean": "DigitalOcean",
    "cloudflare": "Cloudflare",
    "cloudfront": "CloudFront",
    "fastly": "Fastly",
    "akamai": "Akamai",
    "bunnycdn": "BunnyCDN",
    "z_ai": "Z.ai",
    "x_com": "X.com",
    "openrouter": "OpenRouter",
    "deepseek": "DeepSeek",
    "gitlab": "GitLab",
    "dockerhub": "Docker Hub",
    "huggingface": "Hugging Face",
    "copilot": "GitHub Copilot",
    "cursor": "Cursor",
    "sber": "Sber",
    "tbank": "T-Bank",
    "vtb": "VTB",
    "alfa": "Alfa-Bank",
    "gazprombank": "Gazprombank",
    "nspk": "NSPK",
    "vk": "VK",
    "yandex": "Yandex",
    "max": "MAX",
    "avito": "Avito",
    "gosuslugi": "Gosuslugi",
    "fns": "FNS",
    "sfr": "SFR",
    "x5": "X5",
    "magnit": "Magnit",
    "ozon": "Ozon",
    "wildberries": "Wildberries",
    "lenta": "Lenta",
    "dns_shop": "DNS Shop",
    "mvideo": "M.Video",
    "psb": "PSB",
    "sovcombank": "Sovcombank",
    "rosbank": "Rosbank",
    "rostelecom": "Rostelecom",
    "mts": "MTS",
    "megafon": "MegaFon",
    "beeline": "Beeline",
    "tele2": "t2 / Tele2",
    "pochta": "Russian Post",
    "cdek": "CDEK",
    "hh": "HH.ru",
    "dgis": "2GIS",
    "okko": "Okko",
    "ivi": "IVI",
    "wink": "Wink",
    "rutube": "Rutube",
    "vkusvill": "VkusVill",
    "citilink": "Citilink",
    "lamoda": "Lamoda",
    "raiffeisen": "Raiffeisen",
}

# Per-IP sliding window: at most RATE_LIMIT_REQUESTS generations per RATE_LIMIT_WINDOW seconds (#84).
_generate_history: dict[str, deque] = {}
RATE_LIMIT_REQUESTS = 10
RATE_LIMIT_WINDOW = 60


class GenerateRequest(BaseModel):
    services: list[str]
    format: str
    ipv6: bool = False


def _count_lines(path):
    try:
        with open(path) as f:
            return sum(1 for line in f if line.strip())
    except OSError:
        return 0


def client_ip(request: Request):
    real_ip = request.headers.get("x-real-ip")
    if real_ip:
        return real_ip.strip()
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client:
        return request.client.host
    return "unknown"


def prune_rate_limits(now):
    cutoff = now - RATE_LIMIT_WINDOW
    for ip in list(_generate_history):
        hist = _generate_history[ip]
        while hist and hist[0] <= cutoff:
            hist.popleft()
        if not hist:
            del _generate_history[ip]


def check_rate_limit(ip, now):
    """Return seconds to wait if the IP is over the limit, else record the request and return 0."""
    prune_rate_limits(now)
    hist = _generate_history.setdefault(ip, deque())
    if len(hist) >= RATE_LIMIT_REQUESTS:
        return max(1, int(hist[0] + RATE_LIMIT_WINDOW - now + 0.999))
    hist.append(now)
    return 0


def load_services():
    result = []
    if not os.path.isdir(SERVICES_DIR):
        return result
    for d in sorted(os.listdir(SERVICES_DIR)):
        if d.startswith("_") or d == "__pycache__":
            continue
        dp = os.path.join(SERVICES_DIR, d)
        if not os.path.isdir(dp):
            continue
        lf = os.path.join(dp, f"{d}.txt")
        v6f = os.path.join(dp, f"{d}.v6.txt")
        if os.path.exists(lf) or os.path.exists(v6f):
            label = LABEL_OVERRIDES.get(d, d.replace("_", " ").replace("-", " ").title())
            result.append({
                "name": d,
                "label": label,
                "count": _count_lines(lf) if os.path.exists(lf) else 0,
                "count_v6": _count_lines(v6f) if os.path.exists(v6f) else 0,
            })
    return result


def get_list_path(service_name: str, ipv6=False):
    suffix = ".v6.txt" if ipv6 else ".txt"
    return os.path.join(SERVICES_DIR, service_name, f"{service_name}{suffix}")


def collect_cidrs(services, include_ipv6=False):
    seen = {}
    files = []
    for svc in services:
        files.append(get_list_path(svc, ipv6=False))
        if include_ipv6:
            files.append(get_list_path(svc, ipv6=True))
    for lf in files:
        if not os.path.exists(lf):
            continue
        with open(lf) as f:
            for line in f:
                cidr = line.strip()
                if not cidr:
                    continue
                try:
                    net = ipaddress.ip_network(cidr, strict=False)
                    key = str(net)
                except ValueError:
                    continue
                if key not in seen and validate_cidr(key):
                    seen[key] = key
    return sorted(
        seen.keys(),
        key=lambda x: (ipaddress.ip_network(x).version, ipaddress.ip_network(x)),
    )


@app.get("/api/services")
def api_services():
    return load_services()


@app.post("/api/generate")
async def api_generate(req: GenerateRequest, request: Request):
    wait = check_rate_limit(client_ip(request), time.time())
    if wait:
        raise HTTPException(429, f"Rate limit: wait {wait}s")

    if not req.services:
        raise HTTPException(400, "No services selected")

    available = {s["name"] for s in load_services()}
    invalid = set(req.services) - available
    if invalid:
        raise HTTPException(400, f"Unknown services: {', '.join(invalid)}")

    valid_formats = set(CONTENT_TYPES.keys())
    if req.format not in valid_formats:
        raise HTTPException(400, f"Unknown format: {req.format}")

    cidrs = collect_cidrs(req.services, include_ipv6=req.ipv6)

    list_name = "splitforge_all" if len(req.services) > 1 else f"splitforge_{req.services[0]}"
    content = format_cidrs(cidrs, req.format, list_name, include_ipv6=req.ipv6)
    ext = FILE_EXTENSIONS[req.format]
    ct = CONTENT_TYPES[req.format]
    date_str = datetime.now().strftime("%Y-%m-%d")
    file_tag = {"amnezia": "json_hostname"}.get(req.format, req.format)
    filename = f"splitforge_{file_tag}_{date_str}.{ext}"

    from io import BytesIO
    return StreamingResponse(
        BytesIO(content.encode("utf-8")),
        media_type=ct,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


app.mount("/", StaticFiles(directory=os.path.join(BASE_DIR, "static"), html=True), name="static")
