# SplitForge

IP prefix lists of popular services for network engineers. Select services, pick a format, download a ready-to-import file.

## What It Does

SplitForge builds up-to-date CIDR lists for popular services, for use in routing policies (for example, tagging prefixes with BGP communities), firewall address lists and traffic engineering. Instead of manually maintaining IP ranges for each service, you check the boxes, choose a format, and get a file.

**Output:** JSON, MikroTik address-list scripts, and plain-text formats accepted by most routers and network clients.

## Quick Start

```bash
# Clone
git clone git@github.com:ralimov992/SplitForge.git
cd SplitForge

# Run with Docker
docker-compose up --build

# Open http://localhost:8000
```

### Without Docker

```bash
# Install dependencies
pip install -r requirements.txt

# Run
uvicorn app:app --host 0.0.0.0 --port 8000
```

### Development

```bash
pip install -r requirements-dev.txt pre-commit
pre-commit install   # gitleaks blocks commits with secrets or host data
python -m pytest
```

## Available Services

Services are grouped into two sets: international services and regional services. Each set can be routed by its own policy.

### International services

| Category | Services |
|----------|----------|
| Cloud | AWS, Google, Azure, DigitalOcean, Hetzner |
| CDN | Cloudflare, CloudFront, Fastly, Akamai, BunnyCDN (opt-in; large shared nets) |
| AI | OpenAI, Claude, Grok, OpenRouter, Exa, Z.ai, MiniMax, Qwen, Kimi, Mistral, DeepSeek, Perplexity, Gemini, GitHub Copilot, Hugging Face |
| Social | YouTube, Facebook, WhatsApp, Telegram, X.com, Instagram, LinkedIn, Twitch, Discord, Reddit |
| Streaming | Netflix, Spotify |
| Games | Steam |
| Travel | Booking, Airbnb |
| Work | Zoom |
| Dev | GitHub, GitLab, Docker Hub |
| Files | Dropbox |
| Other | RuTracker, Wikipedia |

### Regional services

| Category | Services |
|----------|----------|
| Banks & NSPK | Sber, T-Bank, VTB, Alfa-Bank, Gazprombank, NSPK, PSB, Sovcombank, Rosbank, Raiffeisen |
| IT & services | VK, Yandex, MAX, Avito, HH.ru, 2GIS |
| Marketplaces | Ozon, Wildberries |
| Retail | X5, Magnit, Lenta, DNS Shop, M.Video, VkusVill, Citilink, Lamoda |
| Delivery | Russian Post, CDEK |
| Streaming | Okko, IVI, Wink, Rutube |
| Government | Gosuslugi, FNS, SFR |
| ISP / Providers | Rostelecom, MTS, MegaFon, Beeline, t2 / Tele2 |

Each service has its own update script that fetches current CIDR ranges from official APIs or DNS. Scripts run daily via GitHub Actions (03:00 UTC = 06:00 MSK). To pull fresh data locally:

```bash
git pull && docker-compose up -d --build
```

## Output Formats

| Format | Description |
|--------|-------------|
| `amnezia` | **JSON + hostname**: array of objects (`hostname`, `ip`, `ips`) |
| `mikrotik` | MikroTik firewall address-list script |
| `text` | One CIDR per line |
| `comma` | Comma-separated on a single line |
| `json` | **JSON plain**: array of CIDR strings |

## API

### `GET /api/services`

Lists available services with IPv4 (`count`) and IPv6 (`count_v6`) CIDR counts.

### `POST /api/generate`

Generates and downloads a file. Rate-limited to 10 requests per minute per client IP. Set `ipv6` to `true` to merge `<service>.v6.txt` ranges (needed for dual-stack clients, so IPv6 traffic follows the same routing policy).

```json
{
  "services": ["youtube", "aws", "discord"],
  "format": "json",
  "ipv6": false
}
```

Returns a downloadable file.

## Updating Service Data

Data is updated automatically by GitHub Actions (daily at 06:00 MSK). To pull fresh data locally:

```bash
git pull && docker-compose up -d --build
```

To run a specific update script manually (inside Docker):

```bash
docker exec splitforge python /app/services/youtube/youtube_update.py
```

How each service's IP ranges are determined (official APIs, BGP/ASN, DNS resolution): [services/README.md](services/README.md)

## Project Structure

```
splitforge/
├── app.py                  # FastAPI backend
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .github/
│   └── workflows/
│       └── update-services.yml  # GitHub Actions: daily script runner
├── static/
│   └── index.html          # Frontend (single file, zero deps)
├── services/
│   ├── youtube/
│   │   ├── youtube.txt
│   │   └── youtube_update.py
│   └── ...
├── validators.py           # CIDR validation
└── formatters.py           # Output format converters
```

## Validation

CIDRs are validated to exclude:
- Private ranges (RFC1918)
- CGNAT, loopback, link-local, multicast, reserved
- TEST-NET ranges

`NON_BLOCKED_RU` in `validators.py` is empty — no extra networks are filtered at validation time. Regional services are selected explicitly and must pass through. Do not populate `NON_BLOCKED_RU` without review.

## Deployment

The app runs on Docker behind Nginx with Let's Encrypt. See `docker-compose.yml` for the container setup.

```nginx
server {
    listen 443 ssl;
    server_name split.example.com;

    ssl_certificate /etc/letsencrypt/live/split.example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/split.example.com/privkey.pem;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

## License

MIT
