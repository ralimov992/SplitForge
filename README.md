# SplitForge

Web tool for generating IP split-tunneling lists. Select services, pick a format, download a ready-to-import file.

## What It Does

SplitForge automates the creation of CIDR lists for VPN split tunneling. Instead of manually maintaining IP ranges for each service, you check the boxes, choose a format, and get a file.

**Supported clients:** Amnezia VPN, MikroTik, and any client that accepts CIDR lists.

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

# Install dig (required for DNS resolution)
# Debian/Ubuntu: apt-get install dnsutils
# macOS: brew install bind

# Run
uvicorn app:app --host 0.0.0.0 --port 8000
```

## Available Services

| Category | Services |
|----------|----------|
| Cloud | AWS, GCP, Azure, Cloudflare, Hetzner |
| AI | OpenAI, Claude, Grok, Exa |
| Social | YouTube, Facebook, WhatsApp, Instagram, LinkedIn, X.com, Twitter, Discord, Twitch |
| Files | Dropbox |
| Other | GitHub, RuTracker |

Each service has its own update script that fetches current CIDR ranges from official APIs or DNS.

## Output Formats

| Format | Description |
|--------|-------------|
| `amnezia` | Amnezia VPN JSON |
| `mikrotik` | MikroTik firewall address-list script |
| `text` | One CIDR per line |
| `comma` | Comma-separated on a single line |
| `json` | Plain JSON array |

## API

### `GET /api/services`

Lists available services with CIDR counts.

### `POST /api/generate`

Generates and downloads a file. Rate-limited to one request per 2 minutes.

```json
{
  "services": ["youtube", "aws", "discord"],
  "format": "amnezia"
}
```

Returns a downloadable file.

## Updating Service Data

Each service folder contains an update script. Run it to refresh the CIDR list:

```bash
cd services/youtube
python3 youtube_update.py
```

Scripts accept an optional output path:

```bash
python3 youtube_update.py /path/to/output.json
```

How each service's IP ranges are determined (official APIs, BGP/ASN, DNS resolution): [services/README.md](services/README.md)

## Project Structure

```
splitforge/
├── app.py                  # FastAPI backend
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── static/
│   └── index.html          # Frontend (single file, zero deps)
├── services/
│   ├── youtube/
│   │   ├── youtube.json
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
- Non-blocklisted Russian IPs (Yandex, Mail.ru, VK, etc.)

Blocklisted Russian CIDRs pass through — those are the ones that need VPN.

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
