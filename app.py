import asyncio
import glob
import ipaddress
import json
import os
import subprocess
import sys
import time
from datetime import datetime

from fastapi import FastAPI, HTTPException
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
}

_last_generate_time = 0
RATE_LIMIT_SECONDS = 120


class GenerateRequest(BaseModel):
    services: list[str]
    format: str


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
        jf = os.path.join(dp, f"{d}.json")
        if os.path.exists(jf):
            try:
                with open(jf) as f:
                    data = json.load(f)
                label = LABEL_OVERRIDES.get(d, d.replace("_", " ").replace("-", " ").title())
                result.append({"name": d, "label": label, "count": len(data)})
            except json.JSONDecodeError:
                pass
    return result


def get_update_script(service_name: str):
    script = os.path.join(SERVICES_DIR, service_name, f"{service_name}_update.py")
    if os.path.exists(script):
        return script
    return None


def get_json_path(service_name: str):
    return os.path.join(SERVICES_DIR, service_name, f"{service_name}.json")


@app.get("/api/services")
def api_services():
    return load_services()


@app.post("/api/generate")
async def api_generate(req: GenerateRequest):
    global _last_generate_time
    now = time.time()
    if now - _last_generate_time < RATE_LIMIT_SECONDS:
        remaining = int(RATE_LIMIT_SECONDS - (now - _last_generate_time))
        raise HTTPException(429, f"Rate limit: wait {remaining}s")
    _last_generate_time = now

    available = {s["name"] for s in load_services()}
    invalid = set(req.services) - available
    if invalid:
        raise HTTPException(400, f"Unknown services: {', '.join(invalid)}")

    valid_formats = set(CONTENT_TYPES.keys())
    if req.format not in valid_formats:
        raise HTTPException(400, f"Unknown format: {req.format}")

    scripts = []
    for svc in req.services:
        script = get_update_script(svc)
        if script:
            scripts.append((svc, script))

    if scripts:
        async def run_script(svc, script):
            json_path = get_json_path(svc)
            proc = await asyncio.create_subprocess_exec(
                sys.executable, script, json_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=60)
            return proc.returncode, stdout.decode(), stderr.decode()

        tasks = [run_script(svc, sc) for svc, sc in scripts]
        results = await asyncio.gather(*tasks, return_exceptions=True)

    seen = {}
    for svc in req.services:
        jf = get_json_path(svc)
        if not os.path.exists(jf):
            continue
        try:
            with open(jf) as f:
                data = json.load(f)
        except json.JSONDecodeError:
            continue
        for entry in data:
            cidr = entry.get("hostname", "")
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
