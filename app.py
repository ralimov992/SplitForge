import ipaddress
import os
import time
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
    "z_ai": "Z.ai",
    "x_com": "X.com",
    "openrouter": "OpenRouter",
    "deepseek": "DeepSeek",
    "gitlab": "GitLab",
    "dockerhub": "Docker Hub",
    "huggingface": "Hugging Face",
    "copilot": "GitHub Copilot",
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

_last_generate_times = {}
RATE_LIMIT_SECONDS = 120


class GenerateRequest(BaseModel):
    services: list[str]
    format: str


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
    cutoff = now - RATE_LIMIT_SECONDS
    stale = [ip for ip, t in _last_generate_times.items() if t < cutoff]
    for ip in stale:
        del _last_generate_times[ip]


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
        if os.path.exists(lf):
            try:
                with open(lf) as f:
                    count = sum(1 for line in f if line.strip())
                label = LABEL_OVERRIDES.get(d, d.replace("_", " ").replace("-", " ").title())
                result.append({"name": d, "label": label, "count": count})
            except OSError:
                pass
    return result


def get_list_path(service_name: str):
    return os.path.join(SERVICES_DIR, service_name, f"{service_name}.txt")


@app.get("/api/services")
def api_services():
    return load_services()


@app.post("/api/generate")
async def api_generate(req: GenerateRequest, request: Request):
    now = time.time()
    prune_rate_limits(now)
    ip = client_ip(request)
    last = _last_generate_times.get(ip, 0)
    if now - last < RATE_LIMIT_SECONDS:
        remaining = int(RATE_LIMIT_SECONDS - (now - last))
        raise HTTPException(429, f"Rate limit: wait {remaining}s")

    if not req.services:
        raise HTTPException(400, "No services selected")

    available = {s["name"] for s in load_services()}
    invalid = set(req.services) - available
    if invalid:
        raise HTTPException(400, f"Unknown services: {', '.join(invalid)}")

    valid_formats = set(CONTENT_TYPES.keys())
    if req.format not in valid_formats:
        raise HTTPException(400, f"Unknown format: {req.format}")

    _last_generate_times[ip] = now

    seen = {}
    for svc in req.services:
        lf = get_list_path(svc)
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

    cidrs = sorted(seen.keys(), key=lambda x: ipaddress.ip_network(x))

    list_name = "splitforge_all" if len(req.services) > 1 else f"splitforge_{req.services[0]}"
    content = format_cidrs(cidrs, req.format, list_name)
    ext = FILE_EXTENSIONS[req.format]
    ct = CONTENT_TYPES[req.format]
    date_str = datetime.now().strftime("%Y-%m-%d")
    filename = f"splitforge_{req.format}_{date_str}.{ext}"

    from io import BytesIO
    return StreamingResponse(
        BytesIO(content.encode("utf-8")),
        media_type=ct,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


app.mount("/", StaticFiles(directory=os.path.join(BASE_DIR, "static"), html=True), name="static")
